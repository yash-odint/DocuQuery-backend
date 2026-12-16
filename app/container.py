"""Composition root: the one place that wires concrete adapters into services."""

from dataclasses import dataclass
from datetime import timedelta

from app.core.config import Settings
from app.ingestion.chunker import RecursiveChunker
from app.parsers.registry import default_registry
from app.providers.factory import build_embedder, build_llm, build_vector_store
from app.repositories.memory import InMemoryDocumentRepository, InMemorySessionRepository
from app.services.answering import AnsweringService
from app.services.clock import Clock, utc_now
from app.services.ingestion import IngestionService
from app.services.retrieval import RetrievalService
from app.services.session import SessionService


@dataclass
class Container:
    sessions: SessionService
    ingestion: IngestionService
    retrieval: RetrievalService
    answering: AnsweringService


def build_container(settings: Settings, clock: Clock = utc_now) -> Container:
    embedder = build_embedder(settings)
    vector_store = build_vector_store(settings)
    llm = build_llm(settings)
    session_repo = InMemorySessionRepository()
    document_repo = InMemoryDocumentRepository()

    min_similarity = settings.min_similarity
    if min_similarity is None:
        min_similarity = 0.30 if settings.embedder == "minilm" else 0.05

    retrieval = RetrievalService(
        embedder=embedder,
        vector_store=vector_store,
        default_top_k=settings.top_k,
        min_similarity=min_similarity,
    )
    return Container(
        sessions=SessionService(
            sessions=session_repo,
            documents=document_repo,
            vector_store=vector_store,
            ttl=timedelta(seconds=settings.session_ttl_seconds),
            clock=clock,
        ),
        ingestion=IngestionService(
            parsers=default_registry(),
            chunker=RecursiveChunker(settings.chunk_size, settings.chunk_overlap),
            embedder=embedder,
            vector_store=vector_store,
            documents=document_repo,
            max_upload_bytes=settings.max_upload_bytes,
            clock=clock,
        ),
        retrieval=retrieval,
        answering=AnsweringService(retrieval=retrieval, llm=llm),
    )
