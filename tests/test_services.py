from collections.abc import AsyncIterator

import pytest

from app.container import Container
from app.core.exceptions import (
    DocumentNotFoundError,
    FileTooLargeError,
    SessionNotFoundError,
    UnsupportedFileTypeError,
)
from app.providers.llm.base import LLM, Prompt
from app.services.answering import NO_ANSWER, AnsweringService, build_prompt
from tests.conftest import FakeClock

pytestmark = pytest.mark.anyio

EIFFEL = (
    b"The Eiffel Tower is a wrought-iron lattice tower on the Champ de Mars in Paris. "
    b"It was completed in 1889 as the entrance arch for the World's Fair.\n\n"
    b"Bananas are an elongated, edible fruit produced by several kinds of large "
    b"flowering plants. They are rich in potassium and usually yellow when ripe."
)


async def _collect(stream) -> list:
    return [e async for e in stream]


# --- Sessions -------------------------------------------------------------


async def test_session_expires_after_ttl(container: Container, clock: FakeClock):
    session = await container.sessions.create()
    clock.advance(seconds=3599)
    await container.sessions.get_active(session.id)  # refreshes (sliding expiry)

    clock.advance(seconds=3599)
    assert (await container.sessions.get_active(session.id)).id == session.id

    clock.advance(seconds=3600)
    with pytest.raises(SessionNotFoundError):
        await container.sessions.get_active(session.id)


@pytest.mark.parametrize("token", [None, "", "made-up-token"])
async def test_unknown_session_is_rejected(container: Container, token):
    with pytest.raises(SessionNotFoundError):
        await container.sessions.get_active(token)


async def test_cleanup_removes_expired_sessions_and_their_data(
    container: Container, clock: FakeClock
):
    old = await container.sessions.create()
    await container.ingestion.ingest(old.id, "e.txt", EIFFEL)
    clock.advance(minutes=30)
    fresh = await container.sessions.create()
    clock.advance(minutes=31)  # old is 61 min idle, fresh is 31

    assert await container.sessions.cleanup_expired() == 1
    assert await container.ingestion.list_documents(old.id) == []
    assert await container.retrieval.retrieve(old.id, "Eiffel Tower") == []
    assert (await container.sessions.get_active(fresh.id)).id == fresh.id


# --- Ingestion ------------------------------------------------------------


async def test_ingest_stores_document_and_chunks(container: Container):
    session = await container.sessions.create()

    doc = await container.ingestion.ingest(session.id, "e.txt", EIFFEL)

    assert doc.num_pages == 1
    assert doc.num_chunks >= 2  # chunk_size=200 in tests
    assert await container.ingestion.list_documents(session.id) == [doc]


async def test_ingest_rejects_unsupported_and_oversized_files(container: Container):
    session = await container.sessions.create()

    with pytest.raises(UnsupportedFileTypeError):
        await container.ingestion.ingest(session.id, "x.docx", b"data")
    with pytest.raises(FileTooLargeError):
        await container.ingestion.ingest(session.id, "big.txt", b"a" * (10 * 1024 * 1024 + 1))


async def test_delete_document_removes_it_from_retrieval(container: Container):
    session = await container.sessions.create()
    doc = await container.ingestion.ingest(session.id, "e.txt", EIFFEL)

    await container.ingestion.delete_document(session.id, doc.id)

    assert await container.retrieval.retrieve(session.id, "Eiffel Tower") == []
    with pytest.raises(DocumentNotFoundError):
        await container.ingestion.delete_document(session.id, doc.id)


# --- Retrieval ------------------------------------------------------------


async def test_retrieval_ranks_relevant_chunk_first(container: Container):
    session = await container.sessions.create()
    await container.ingestion.ingest(session.id, "e.txt", EIFFEL)

    results = await container.retrieval.retrieve(session.id, "When was the Eiffel Tower built?")

    assert "Eiffel" in results[0].chunk.text


async def test_retrieval_drops_irrelevant_chunks(container: Container):
    session = await container.sessions.create()
    await container.ingestion.ingest(session.id, "e.txt", EIFFEL)

    assert await container.retrieval.retrieve(session.id, "quantum chromodynamics") == []


# --- Answering ------------------------------------------------------------


async def test_answer_streams_citations_tokens_done(container: Container):
    session = await container.sessions.create()
    await container.ingestion.ingest(session.id, "e.txt", EIFFEL)

    events = await _collect(
        container.answering.answer(session.id, "When was the Eiffel Tower completed?")
    )

    types = [e.type for e in events]
    assert types[0] == "citations" and types[-1] == "done"
    assert set(types[1:-1]) == {"token"}
    answer = "".join(e.data["text"] for e in events if e.type == "token")
    assert "1889" in answer and "[1]" in answer
    assert events[0].data["citations"][0]["filename"] == "e.txt"


async def test_answer_refuses_without_relevant_context(container: Container):
    session = await container.sessions.create()

    events = await _collect(container.answering.answer(session.id, "What is the capital of Peru?"))

    assert [e.type for e in events] == ["citations", "token", "done"]
    assert events[0].data == {"citations": []}
    assert events[1].data["text"] == NO_ANSWER
    assert events[2].data == {"grounded": False}


async def test_llm_failure_yields_error_event(container: Container):
    class BrokenLLM(LLM):
        async def stream(self, prompt: Prompt) -> AsyncIterator[str]:
            yield "partial "
            raise RuntimeError("provider down")

    session = await container.sessions.create()
    await container.ingestion.ingest(session.id, "e.txt", EIFFEL)
    answering = AnsweringService(container.retrieval, BrokenLLM())

    events = await _collect(answering.answer(session.id, "Eiffel Tower"))

    assert events[-1].type == "error"


def test_prompt_numbers_passages_and_states_rules(container: Container):
    from app.domain.models import Chunk, ScoredChunk

    chunk = Chunk("c", "d", "s", "r.pdf", 3, 0, "Some fact.")
    prompt = build_prompt("Q?", [ScoredChunk(chunk, 0.9)])

    assert "ONLY" in prompt.system and NO_ANSWER in prompt.system
    assert "[1] (r.pdf, page 3)\nSome fact." in prompt.render_user()
