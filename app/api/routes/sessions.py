from typing import Annotated

from fastapi import APIRouter, Depends, status

from app.api.dependencies import CurrentSession, get_session_service
from app.api.schemas import SessionResponse
from app.services.session import SessionService

router = APIRouter(prefix="/sessions", tags=["sessions"])


@router.post("", status_code=status.HTTP_201_CREATED, response_model=SessionResponse)
async def create_session(
    sessions: Annotated[SessionService, Depends(get_session_service)],
) -> SessionResponse:
    return SessionResponse.from_domain(await sessions.create())


@router.delete("/current", status_code=status.HTTP_204_NO_CONTENT)
async def end_session(
    session: CurrentSession,
    sessions: Annotated[SessionService, Depends(get_session_service)],
) -> None:
    await sessions.delete(session.id)
