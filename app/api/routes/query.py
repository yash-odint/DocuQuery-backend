import json
from collections.abc import AsyncIterator
from typing import Annotated

from fastapi import APIRouter, Depends
from fastapi.responses import StreamingResponse

from app.api.dependencies import CurrentSession, get_answering_service
from app.api.schemas import QueryRequest
from app.domain.models import AnswerEvent
from app.services.answering import AnsweringService

router = APIRouter(tags=["query"])


def format_sse(event: AnswerEvent) -> str:
    return f"event: {event.type}\ndata: {json.dumps(event.data)}\n\n"


@router.post(
    "/query",
    response_class=StreamingResponse,
    responses={200: {"content": {"text/event-stream": {}}}},
)
async def query(
    body: QueryRequest,
    session: CurrentSession,
    answering: Annotated[AnsweringService, Depends(get_answering_service)],
) -> StreamingResponse:
    """Stream a grounded answer as Server-Sent Events.

    Events: `citations` (first) → `token` (many) → `done`, or `error`.
    """

    async def events() -> AsyncIterator[str]:
        async for event in answering.answer(session.id, body.question, body.top_k):
            yield format_sse(event)

    return StreamingResponse(
        events(),
        media_type="text/event-stream",
        headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"},
    )
