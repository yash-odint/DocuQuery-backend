import pytest
from fastapi.testclient import TestClient

from app.main import create_app
from tests.conftest import make_settings, parse_sse


def test_minilm_retrieves_paraphrases_and_respects_session_boundaries():
    pytest.importorskip("sentence_transformers")
    question = "Where does the doctor care for sick people?"

    with TestClient(create_app(make_settings(embedder="minilm"))) as client:
        token = client.post("/sessions").json()["session_token"]
        headers = {"X-Session-Token": token}

        for filename, text in [
            ("hospital.txt", "A physician treats patients at the hospital."),
            ("astronomy.txt", "Jupiter has dozens of moons orbiting it."),
        ]:
            response = client.post("/documents", headers=headers, files={"file": (filename, text)})
            assert response.status_code == 201

        response = client.post("/query", headers=headers, json={"question": question})
        assert response.status_code == 200
        events = parse_sse(response.text)
        assert events[0][0] == "citations"
        assert events[0][1]["citations"][0]["filename"] == "hospital.txt"
        assert events[-1] == ("done", {"grounded": True})

        other_token = client.post("/sessions").json()["session_token"]
        for query_headers, query in [
            (headers, "How do I bake sourdough bread?"),
            ({"X-Session-Token": other_token}, question),
        ]:
            response = client.post("/query", headers=query_headers, json={"question": query})
            assert response.status_code == 200
            events = parse_sse(response.text)
            assert events[0] == ("citations", {"citations": []})
            assert events[-1] == ("done", {"grounded": False})
