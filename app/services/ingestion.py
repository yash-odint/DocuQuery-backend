import asyncio
import logging

from app.core.exceptions import DocumentNotFoundError, EmptyDocumentError, FileTooLargeError
from app.domain.models import Chunk, Document, new_id
from app.ingestion.chunker import RecursiveChunker
from app.parsers.registry import ParserRegistry
from app.providers.embedders.base import Embedder
from app.providers.vector_stores.base import VectorStore
from app.repositories.base import DocumentRepository
from app.services.clock import Clock, utc_now

logger = logging.getLogger(__name__)


class IngestionService:
    """file → extract text → chunk → embed → store."""

    def __init__(
        self,
        parsers: ParserRegistry,
        chunker: RecursiveChunker,
        embedder: Embedder,
        vector_store: VectorStore,
        documents: DocumentRepository,
        max_upload_bytes: int,
        clock: Clock = utc_now,
    ) -> None:
        self._parsers = parsers
        self._chunker = chunker
        self._embedder = embedder
        self._vector_store = vector_store
        self._documents = documents
        self._max_upload_bytes = max_upload_bytes
        self._clock = clock

    async def ingest(self, session_id: str, filename: str, data: bytes) -> Document:
        if len(data) > self._max_upload_bytes:
            raise FileTooLargeError(
                f"File exceeds the {self._max_upload_bytes // (1024 * 1024)} MB limit."
            )
        parser = self._parsers.get_for(filename)  # raises 415 before any heavy work

        # Parsing and chunking are CPU-bound: run them off the event loop.
        pages = await asyncio.to_thread(parser.parse, data, filename)
        pieces = await asyncio.to_thread(self._chunker.chunk_pages, pages)
        if not pieces:
            raise EmptyDocumentError(f"'{filename}' contains no text.")

        document_id = new_id()
        chunks = [
            Chunk(
                id=new_id(),
                document_id=document_id,
                session_id=session_id,
                filename=filename,
                page_number=piece.page_number,
                chunk_index=i,
                text=piece.text,
            )
            for i, piece in enumerate(pieces)
        ]
        vectors = await self._embedder.embed([c.text for c in chunks])
        await self._vector_store.add(chunks, vectors)

        document = Document(
            id=document_id,
            session_id=session_id,
            filename=filename,
            num_pages=len(pages),
            num_chunks=len(chunks),
            created_at=self._clock(),
        )
        await self._documents.add(document)
        logger.info("Ingested %s: %d page(s), %d chunk(s)", filename, len(pages), len(chunks))
        return document

    async def list_documents(self, session_id: str) -> list[Document]:
        return await self._documents.list_for_session(session_id)

    async def delete_document(self, session_id: str, document_id: str) -> None:
        if await self._documents.get(session_id, document_id) is None:
            raise DocumentNotFoundError("Document not found.")
        await self._vector_store.delete_document(session_id, document_id)
        await self._documents.delete(session_id, document_id)
