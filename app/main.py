from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse

from app.api.dependencies import get_settings
from app.api.routes import health
from app.core.config import Settings
from app.core.exceptions import DocuQueryError
from app.core.logging import setup_logging


def create_app(settings: Settings | None = None) -> FastAPI:
    if settings is None:
        settings = get_settings()

    setup_logging(settings)

    app = FastAPI(title=settings.app_name)

    app.dependency_overrides["get_settings"] = lambda: settings

    app.include_router(health.router)

    @app.exception_handler(DocuQueryError)
    async def handleException(request: Request, exc: DocuQueryError):
        return JSONResponse(
            status_code=exc.status_code,
            error=exc.message
        )

    return app

app = create_app()

    