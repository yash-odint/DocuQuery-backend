from fastapi.testclient import TestClient

from tests.conftest import FakeClock, parse_sse

TXT = b"The Eiffel Tower is in Paris. It was completed in 1889.\n\nBananas are yellow."


def _upload(client: TestClient, headers, name="e.txt", data=TXT):
    return client.post("/documents", headers=headers, files={"file": (name, data)})


def test_create_session_returns_token(client: TestClient):
    response = client.post("/sessions")

    assert response.status_code == 201
    body = response.json()
    assert len(body["session_token"]) >= 32
    assert "expires_at" in body


def test_endpoints_require_a_valid_session(client: TestClient):
    assert client.get("/documents").status_code == 401
    bad = {"X-Session-Token": "nope"}
    assert client.get("/documents", headers=bad).status_code == 401
    response = client.post("/query", headers=bad, json={"question": "hi"})
    assert response.status_code == 401
    assert response.json() == {"error": "Session not found or expired."}


def test_upload_list_and_delete_document(client: TestClient, session_headers):
    uploaded = _upload(client, session_headers)
    assert uploaded.status_code == 201
    doc = uploaded.json()
    assert doc["filename"] == "e.txt" and doc["num_chunks"] >= 1

    listed = client.get("/documents", headers=session_headers).json()
    assert [d["id"] for d in listed] == [doc["id"]]

    assert client.delete(f"/documents/{doc['id']}", headers=session_headers).status_code == 204
    assert client.get("/documents", headers=session_headers).json() == []
    assert client.delete(f"/documents/{doc['id']}", headers=session_headers).status_code == 404


def test_upload_pdf(client: TestClient, session_headers, make_pdf):
    pdf = make_pdf(["Intro page", "The warranty lasts two years."])

    response = _upload(client, session_headers, "manual.pdf", pdf)

    assert response.status_code == 201
    assert response.json()["num_pages"] == 2


def test_upload_errors_map_to_http_status(client: TestClient, session_headers, make_pdf):
    assert _upload(client, session_headers, "a.docx", b"x").status_code == 415
    assert _upload(client, session_headers, "blank.txt", b"   ").status_code == 422
    assert _upload(client, session_headers, "scan.pdf", make_pdf([""])).status_code == 422


def test_upload_too_large(settings, container):
    from app.main import create_app
    from tests.conftest import make_settings

    small = make_settings(max_upload_bytes=50)
    client = TestClient(create_app(small))
    headers = {"X-Session-Token": client.post("/sessions").json()["session_token"]}

    response = _upload(client, headers, data=b"a" * 51)

    assert response.status_code == 413


def test_query_streams_grounded_answer(client: TestClient, session_headers):
    _upload(client, session_headers)

    response = client.post(
        "/query", headers=session_headers, json={"question": "When was the Eiffel Tower completed?"}
    )

    assert response.status_code == 200
    assert response.headers["content-type"].startswith("text/event-stream")
    events = parse_sse(response.text)
    assert events[0][0] == "citations"
    assert events[-1] == ("done", {"grounded": True})
    answer = "".join(d["text"] for e, d in events if e == "token")
    assert "1889" in answer


def test_documents_are_isolated_between_sessions(client: TestClient, session_headers):
    _upload(client, session_headers)
    other = {"X-Session-Token": client.post("/sessions").json()["session_token"]}

    assert client.get("/documents", headers=other).json() == []
    events = parse_sse(client.post("/query", headers=other, json={"question": "Eiffel Tower"}).text)
    assert events[0] == ("citations", {"citations": []})
    assert events[-1] == ("done", {"grounded": False})


def test_query_validates_input(client: TestClient, session_headers):
    assert client.post("/query", headers=session_headers, json={"question": ""}).status_code == 422
    response = client.post("/query", headers=session_headers, json={"question": "x", "top_k": 99})
    assert response.status_code == 422


def test_expired_session_is_rejected(client: TestClient, session_headers, clock: FakeClock):
    clock.advance(hours=2)

    assert client.get("/documents", headers=session_headers).status_code == 401


def test_end_session(client: TestClient, session_headers):
    assert client.delete("/sessions/current", headers=session_headers).status_code == 204
    assert client.get("/documents", headers=session_headers).status_code == 401


def test_lifespan_starts_and_stops_cleanup_task(settings, container):
    from app.main import create_app

    with TestClient(create_app(settings, container=container)) as client:
        assert client.get("/health").status_code == 200
