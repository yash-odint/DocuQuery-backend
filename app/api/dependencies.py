"""FastAPI dependencies. Routes import from here, never from core/ or services/ wiring."""

from typing import Annotated

from fastapi import Depends, Header, Request

from app.container import Container
from app.core.config import get_settings
from app.domain.models import Session
from app.services.answering import AnsweringService
from app.services.ingestion import IngestionService
from app.services.session import SessionService

__all__ = [
    "get_settings",
    "get_container",
    "get_session_service",
    "get_ingestion_service",
    "get_answering_service",
    "get_current_session",
    "SESSION_HEADER",
]

SESSION_HEADER = "X-Session-Token"


def get_container(request: Request) -> Container:
    return request.app.state.container


def get_session_service(
    container: Annotated[Container, Depends(get_container)],
) -> SessionService:
    return container.sessions


def get_ingestion_service(
    container: Annotated[Container, Depends(get_container)],
) -> IngestionService:
    return container.ingestion


def get_answering_service(
    container: Annotated[Container, Depends(get_container)],
) -> AnsweringService:
    return container.answering


async def get_current_session(
    sessions: Annotated[SessionService, Depends(get_session_service)],
    token: Annotated[str | None, Header(alias=SESSION_HEADER)] = None,
) -> Session:
    return await sessions.get_active(token)


CurrentSession = Annotated[Session, Depends(get_current_session)]
