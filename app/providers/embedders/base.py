from abc import ABC, abstractmethod

Vector = list[float]


class Embedder(ABC):
    """Port: turns texts into fixed-length vectors. Same model for chunks and queries."""

    @property
    @abstractmethod
    def dimension(self) -> int: ...

    @abstractmethod
    async def embed(self, texts: list[str]) -> list[Vector]:
        """Embed a batch of texts, preserving order."""

    async def embed_one(self, text: str) -> Vector:
        return (await self.embed([text]))[0]
