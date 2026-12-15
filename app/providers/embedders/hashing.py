"""Dependency-free placeholder embedder using the feature-hashing trick.

It captures *lexical* overlap (shared words), not meaning: "car" and
"automobile" are unrelated to it. Good enough to exercise the full pipeline
offline and in tests; swap in a real model by adding another Embedder.
"""

import asyncio
import hashlib
import math
from collections import Counter

from app.providers.embedders.base import Embedder, Vector
from app.providers.text import tokenize


class HashingEmbedder(Embedder):
    def __init__(self, dimension: int = 1024) -> None:
        if dimension <= 0:
            raise ValueError("dimension must be positive")
        self._dimension = dimension

    @property
    def dimension(self) -> int:
        return self._dimension

    async def embed(self, texts: list[str]) -> list[Vector]:
        # CPU-bound work: keep it off the event loop.
        return await asyncio.to_thread(self._embed_sync, texts)

    def _embed_sync(self, texts: list[str]) -> list[Vector]:
        return [self._embed_text(t) for t in texts]

    def _embed_text(self, text: str) -> Vector:
        vector = [0.0] * self._dimension
        for token, count in Counter(tokenize(text)).items():
            digest = hashlib.blake2b(token.encode(), digest_size=8).digest()
            h = int.from_bytes(digest, "little")
            index = h % self._dimension
            sign = 1.0 if (h >> 63) & 1 else -1.0
            vector[index] += sign * (1.0 + math.log(count))  # sublinear term frequency

        norm = math.sqrt(sum(v * v for v in vector))
        return [v / norm for v in vector] if norm else vector
