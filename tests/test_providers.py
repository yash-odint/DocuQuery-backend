import math

import pytest

from app.domain.models import Chunk
from app.providers.embedders.hashing import HashingEmbedder
from app.providers.llm.base import ContextPassage, Prompt
from app.providers.llm.fake import FakeLLM, relevant_sentences
from app.providers.text import tokenize
from app.providers.vector_stores.memory import InMemoryVectorStore, cosine_similarity

pytestmark = pytest.mark.anyio


def _chunk(cid: str, session: str = "s1", doc: str = "d1", text: str = "") -> Chunk:
    return Chunk(cid, doc, session, "f.txt", 1, 0, text)


# --- Embedder -------------------------------------------------------------


def test_tokenize_lowercases_and_drops_stopwords():
    assert tokenize("The Eiffel Tower IS in Rome!") == ["eiffel", "tower", "rome"]


def test_tokenize_matches_simple_word_forms():
    assert tokenize("refunds accepted") == tokenize("refund accept")


async def test_plural_in_document_matches_singular_in_question():
    embedder = HashingEmbedder()
    q, doc = await embedder.embed(["get a refund", "Refunds are accepted within 30 days"])

    assert cosine_similarity(q, doc) > 0.3


async def test_embeddings_are_unit_length_and_deterministic():
    embedder = HashingEmbedder(dimension=256)

    [a1, a2] = await embedder.embed(["hello world", "hello world"])

    assert len(a1) == 256
    assert math.isclose(math.sqrt(sum(v * v for v in a1)), 1.0)
    assert a1 == a2


async def test_related_text_scores_higher_than_unrelated():
    embedder = HashingEmbedder()
    query, related, unrelated = await embedder.embed(
        ["eiffel tower height", "The Eiffel Tower is 330 metres tall", "Bananas are yellow"]
    )

    assert cosine_similarity(query, related) > cosine_similarity(query, unrelated)


async def test_empty_text_embeds_to_zero_vector():
    assert await HashingEmbedder(8).embed_one("the and of") == [0.0] * 8


# --- Vector store ---------------------------------------------------------


async def test_search_returns_best_matches_first():
    store = InMemoryVectorStore()
    await store.add([_chunk("a"), _chunk("b"), _chunk("c")], [[1, 0], [0.6, 0.8], [0, 1]])

    results = await store.search("s1", [1, 0], top_k=2)

    assert [r.chunk.id for r in results] == ["a", "b"]
    assert results[0].score == pytest.approx(1.0)


async def test_search_is_scoped_to_session():
    store = InMemoryVectorStore()
    await store.add([_chunk("mine", "s1"), _chunk("theirs", "s2")], [[1, 0], [1, 0]])

    results = await store.search("s1", [1, 0], top_k=10)

    assert [r.chunk.id for r in results] == ["mine"]


async def test_delete_document_and_session():
    store = InMemoryVectorStore()
    await store.add(
        [_chunk("a", doc="d1"), _chunk("b", doc="d2"), _chunk("c", session="s2")],
        [[1, 0], [1, 0], [1, 0]],
    )

    await store.delete_document("s1", "d1")
    assert [r.chunk.id for r in await store.search("s1", [1, 0], 10)] == ["b"]

    await store.delete_session("s1")
    assert await store.search("s1", [1, 0], 10) == []
    assert len(await store.search("s2", [1, 0], 10)) == 1


async def test_add_rejects_mismatched_lengths():
    with pytest.raises(ValueError):
        await InMemoryVectorStore().add([_chunk("a")], [])


# --- Fake LLM -------------------------------------------------------------


def test_relevant_sentences_keeps_overlapping_ones_in_order():
    text = "The tower is in Paris. Bananas are yellow. It was completed in 1889."

    assert relevant_sentences(text, "When was the tower completed?") == [
        "The tower is in Paris.",
        "It was completed in 1889.",
    ]


def test_relevant_sentences_falls_back_to_first():
    assert relevant_sentences("Alpha one. Beta two.", "zebra") == ["Alpha one."]


async def test_fake_llm_streams_cited_answer():
    prompt = Prompt(
        system="",
        question="colour of bananas?",
        passages=(ContextPassage(1, "f.txt, page 1", "Bananas are yellow."),),
    )

    tokens = [t async for t in FakeLLM().stream(prompt)]

    assert len(tokens) > 1
    assert "Bananas are yellow. [1]" in "".join(tokens)
