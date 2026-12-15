import heapq
import math

from app.domain.models import Chunk, ScoredChunk
from app.providers.embedders.base import Vector
from app.providers.vector_stores.base import VectorStore


def cosine_similarity(a: Vector, b: Vector) -> float:
    dot = sum(x * y for x, y in zip(a, b, strict=True))
    norm = math.sqrt(sum(x * x for x in a)) * math.sqrt(sum(y * y for y in b))
    return dot / norm if norm else 0.0


class InMemoryVectorStore(VectorStore):
    """Brute-force cosine search, partitioned by session. Single process only;
    data is lost on restart. Fine for v1 sessions that expire anyway."""

    def __init__(self) -> None:
        self._by_session: dict[str, list[tuple[Chunk, Vector]]] = {}

    async def add(self, chunks: list[Chunk], vectors: list[Vector]) -> None:
        if len(chunks) != len(vectors):
            raise ValueError("chunks and vectors must have the same length")
        for chunk, vector in zip(chunks, vectors, strict=True):
            self._by_session.setdefault(chunk.session_id, []).append((chunk, vector))

    async def search(self, session_id: str, query: Vector, top_k: int) -> list[ScoredChunk]:
        entries = self._by_session.get(session_id, [])
        scored = (ScoredChunk(chunk=c, score=cosine_similarity(query, v)) for c, v in entries)
        return heapq.nlargest(top_k, scored, key=lambda s: s.score)

    async def delete_document(self, session_id: str, document_id: str) -> None:
        entries = self._by_session.get(session_id)
        if entries is not None:
            self._by_session[session_id] = [
                (c, v) for c, v in entries if c.document_id != document_id
            ]

    async def delete_session(self, session_id: str) -> None:
        self._by_session.pop(session_id, None)
