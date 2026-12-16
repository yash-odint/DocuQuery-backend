"""Build provider adapters from config. A new provider = a new class + one entry here."""

from collections.abc import Callable

from app.core.config import Settings
from app.providers.embedders.base import Embedder
from app.providers.embedders.hashing import HashingEmbedder
from app.providers.embedders.minilm import MiniLMEmbedder
from app.providers.llm.base import LLM
from app.providers.llm.fake import FakeLLM
from app.providers.vector_stores.base import VectorStore
from app.providers.vector_stores.memory import InMemoryVectorStore

EMBEDDERS: dict[str, Callable[[Settings], Embedder]] = {
    "hashing": lambda s: HashingEmbedder(dimension=s.embedding_dimension),
    "minilm": lambda s: MiniLMEmbedder(),
}

VECTOR_STORES: dict[str, Callable[[Settings], VectorStore]] = {
    "memory": lambda s: InMemoryVectorStore(),
}

LLMS: dict[str, Callable[[Settings], LLM]] = {
    "fake": lambda s: FakeLLM(),
}


def build_embedder(settings: Settings) -> Embedder:
    return EMBEDDERS[settings.embedder](settings)


def build_vector_store(settings: Settings) -> VectorStore:
    return VECTOR_STORES[settings.vector_store](settings)


def build_llm(settings: Settings) -> LLM:
    return LLMS[settings.llm_provider](settings)
