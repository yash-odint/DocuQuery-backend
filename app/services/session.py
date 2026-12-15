import logging
import secrets
from datetime import timedelta

from app.core.exceptions import SessionNotFoundError
from app.domain.models import Session
from app.providers.vector_stores.base import VectorStore
from app.repositories.base import DocumentRepository, SessionRepository
from app.services.clock import Clock, utc_now

logger = logging.getLogger(__name__)


class SessionService:
    """Anonymous sessions: an unguessable token scopes a user's documents.
    Expiry is sliding — each valid use pushes it back by the TTL."""

    def __init__(
        self,
        sessions: SessionRepository,
        documents: DocumentRepository,
        vector_store: VectorStore,
        ttl: timedelta,
        clock: Clock = utc_now,
    ) -> None:
        self._sessions = sessions
        self._documents = documents
        self._vector_store = vector_store
        self._ttl = ttl
        self._clock = clock

    async def create(self) -> Session:
        now = self._clock()
        session = Session(
            id=secrets.token_urlsafe(32), created_at=now, last_seen_at=now, ttl=self._ttl
        )
        await self._sessions.add(session)
        logger.info("Created session %s…", session.id[:8])
        return session

    async def get_active(self, session_id: str | None) -> Session:
        """Return the session and refresh its expiry, or raise if missing/expired."""
        if not session_id:
            raise SessionNotFoundError("Missing session token.")
        session = await self._sessions.get(session_id)
        now = self._clock()
        if session is None or session.is_expired(now):
            if session is not None:
                await self._purge(session.id)
            raise SessionNotFoundError("Session not found or expired.")
        session.last_seen_at = now
        await self._sessions.update(session)
        return session

    async def delete(self, session_id: str) -> None:
        await self._purge(session_id)

    async def cleanup_expired(self) -> int:
        expired = await self._sessions.list_expired(self._clock())
        for session in expired:
            await self._purge(session.id)
        if expired:
            logger.info("Cleaned up %d expired session(s)", len(expired))
        return len(expired)

    async def _purge(self, session_id: str) -> None:
        await self._vector_store.delete_session(session_id)
        await self._documents.delete_for_session(session_id)
        await self._sessions.delete(session_id)
