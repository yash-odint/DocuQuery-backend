from app.domain.models import ScoredChunk
from app.providers.embedders.base import Embedder
from app.providers.vector_stores.base import VectorStore


class RetrievalService:
    """question → embed → top-k similar chunks within the session."""

    def __init__(
        self,
        embedder: Embedder,
        vector_store: VectorStore,
        default_top_k: int,
        min_similarity: float,
    ) -> None:
        self._embedder = embedder
        self._vector_store = vector_store
        self._default_top_k = default_top_k
        self._min_similarity = min_similarity

    async def retrieve(
        self, session_id: str, question: str, top_k: int | None = None
    ) -> list[ScoredChunk]:
        query = await self._embedder.embed_one(question)
        results = await self._vector_store.search(session_id, query, top_k or self._default_top_k)
        # Weak matches are worse than none: they invite answers the docs don't support.
        return [r for r in results if r.score >= self._min_similarity]
