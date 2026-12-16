import asyncio

from app.providers.embedders.base import Embedder, Vector


class MiniLMEmbedder(Embedder):
    """Local English sentence embeddings for passages and queries."""

    def __init__(self) -> None:
        try:
            from sentence_transformers import SentenceTransformer
        except ModuleNotFoundError as exc:
            if exc.name != "sentence_transformers":
                raise
            raise RuntimeError(
                "The MiniLM embedder requires the semantic extra. Install it with "
                'pip install -e ".[semantic]".'
            ) from exc

        self._model = SentenceTransformer("sentence-transformers/all-MiniLM-L6-v2", device="cpu")

    @property
    def dimension(self) -> int:
        return 384

    async def embed(self, texts: list[str]) -> list[Vector]:
        if not texts:
            return []
        vectors = await asyncio.to_thread(
            self._model.encode,
            texts,
            convert_to_numpy=True,
            normalize_embeddings=True,
            show_progress_bar=False,
        )
        return vectors.tolist()
