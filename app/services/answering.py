import logging
from collections.abc import AsyncIterator
from dataclasses import asdict

from app.domain.models import AnswerEvent, Citation, ScoredChunk
from app.providers.llm.base import LLM, ContextPassage, Prompt
from app.services.retrieval import RetrievalService

logger = logging.getLogger(__name__)

SYSTEM_PROMPT = """You are DocuQuery, an assistant that answers questions using ONLY \
the numbered context passages provided.

Rules:
- Use only facts stated in the context. Do not use outside knowledge.
- Cite every claim with the passage number in square brackets, e.g. [1] or [2][3].
- If the context does not contain the answer, reply exactly: "{no_answer}"
- Be concise."""

NO_ANSWER = "I couldn't find information about that in the uploaded documents."

SNIPPET_CHARS = 300


def build_prompt(question: str, results: list[ScoredChunk]) -> Prompt:
    passages = tuple(
        ContextPassage(
            number=i,
            source=f"{r.chunk.filename}, page {r.chunk.page_number}",
            text=r.chunk.text,
        )
        for i, r in enumerate(results, start=1)
    )
    return Prompt(
        system=SYSTEM_PROMPT.format(no_answer=NO_ANSWER),
        question=question,
        passages=passages,
    )


def build_citations(results: list[ScoredChunk]) -> list[Citation]:
    return [
        Citation(
            number=i,
            document_id=r.chunk.document_id,
            filename=r.chunk.filename,
            page_number=r.chunk.page_number,
            chunk_id=r.chunk.id,
            score=round(r.score, 4),
            snippet=r.chunk.text[:SNIPPET_CHARS],
        )
        for i, r in enumerate(results, start=1)
    ]


class AnsweringService:
    """Retrieves context, then streams a grounded answer as typed events:
    `citations` (once, first) → `token`* → `done`; or `error` on failure."""

    def __init__(self, retrieval: RetrievalService, llm: LLM) -> None:
        self._retrieval = retrieval
        self._llm = llm

    async def answer(
        self, session_id: str, question: str, top_k: int | None = None
    ) -> AsyncIterator[AnswerEvent]:
        results = await self._retrieval.retrieve(session_id, question, top_k)
        citations = build_citations(results)
        yield AnswerEvent("citations", {"citations": [asdict(c) for c in citations]})

        if not results:
            # Refuse without calling the LLM: nothing to ground an answer in.
            yield AnswerEvent("token", {"text": NO_ANSWER})
            yield AnswerEvent("done", {"grounded": False})
            return

        try:
            async for text in self._llm.stream(build_prompt(question, results)):
                yield AnswerEvent("token", {"text": text})
        except Exception:
            logger.exception("LLM streaming failed")
            yield AnswerEvent("error", {"message": "The answer could not be generated."})
            return
        yield AnswerEvent("done", {"grounded": True})
