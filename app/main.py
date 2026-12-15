import asyncio
import contextlib
import logging
from collections.abc import AsyncGenerator
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse

from app.api.dependencies import get_settings
from app.api.routes import documents, health, query, sessions
from app.container import Container, build_container
from app.core.config import Settings
from app.core.exceptions import DocuQueryError
from app.core.logging import setup_logging

logger = logging.getLogger(__name__)


async def _cleanup_loop(container: Container, interval_seconds: int) -> None:
    while True:
        await asyncio.sleep(interval_seconds)
        try:
            await container.sessions.cleanup_expired()
        except Exception:
            logger.exception("Session cleanup failed")


def create_app(settings: Settings | None = None, container: Container | None = None) -> FastAPI:
    if settings is None:
        settings = get_settings()
    if container is None:
        container = build_container(settings)

    setup_logging(settings)

    @asynccontextmanager
    async def lifespan(app: FastAPI) -> AsyncGenerator[None]:
        task = asyncio.create_task(_cleanup_loop(container, settings.cleanup_interval_seconds))
        try:
            yield
        finally:
            task.cancel()
            with contextlib.suppress(asyncio.CancelledError):
                await task

    app = FastAPI(title=settings.app_name, lifespan=lifespan)
    app.state.container = container
    # Key must be the function object routes pass to Depends(), not its name.
    app.dependency_overrides[get_settings] = lambda: settings

    app.include_router(health.router)
    app.include_router(sessions.router)
    app.include_router(documents.router)
    app.include_router(query.router)

    @app.exception_handler(DocuQueryError)
    async def handle_docuquery_error(request: Request, exc: DocuQueryError) -> JSONResponse:
        return JSONResponse(status_code=exc.status_code, content={"error": exc.message})

    return app


app = create_app()
