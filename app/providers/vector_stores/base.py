from abc import ABC, abstractmethod

from app.domain.models import Chunk, ScoredChunk
from app.providers.embedders.base import Vector


class VectorStore(ABC):
    """Port: stores chunk vectors and returns the most similar ones.

    Every search is scoped to a session — documents never leak across sessions.
    """

    @abstractmethod
    async def add(self, chunks: list[Chunk], vectors: list[Vector]) -> None: ...

    @abstractmethod
    async def search(self, session_id: str, query: Vector, top_k: int) -> list[ScoredChunk]:
        """Return up to `top_k` chunks from `session_id`, best match first."""

    @abstractmethod
    async def delete_document(self, session_id: str, document_id: str) -> None: ...

    @abstractmethod
    async def delete_session(self, session_id: str) -> None: ...
