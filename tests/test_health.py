from typing import Annotated

from fastapi import Depends
from fastapi.testclient import TestClient

from app.api.dependencies import get_settings
from app.core.config import Settings
from app.core.exceptions import DocuQueryError
from app.main import create_app
from tests.conftest import make_settings


def test_health_returns_ok(client: TestClient):
    response = client.get("/health")

    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_custom_settings_set_app_title():
    app = create_app(make_settings(app_name="custom-name"))

    assert app.title == "custom-name"


def test_routes_receive_overridden_settings():
    app = create_app(make_settings(app_name="custom-name"))

    @app.get("/whoami")
    async def whoami(settings: Annotated[Settings, Depends(get_settings)]):
        return {"app_name": settings.app_name}

    response = TestClient(app).get("/whoami")

    assert response.json() == {"app_name": "custom-name"}


def test_docuquery_error_becomes_json_response():
    class TeapotError(DocuQueryError):
        status_code = 418

    app = create_app(make_settings())

    @app.get("/boom")
    async def boom():
        raise TeapotError("short and stout")

    response = TestClient(app).get("/boom")

    assert response.status_code == 418
    assert response.json() == {"error": "short and stout"}
