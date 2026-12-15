from dataclasses import replace
from datetime import datetime

from app.domain.models import Document, Session
from app.repositories.base import DocumentRepository, SessionRepository


class InMemorySessionRepository(SessionRepository):
    def __init__(self) -> None:
        self._sessions: dict[str, Session] = {}

    async def add(self, session: Session) -> None:
        self._sessions[session.id] = replace(session)

    async def get(self, session_id: str) -> Session | None:
        session = self._sessions.get(session_id)
        return replace(session) if session else None

    async def update(self, session: Session) -> None:
        if session.id in self._sessions:
            self._sessions[session.id] = replace(session)

    async def delete(self, session_id: str) -> None:
        self._sessions.pop(session_id, None)

    async def list_expired(self, now: datetime) -> list[Session]:
        return [replace(s) for s in self._sessions.values() if s.is_expired(now)]


class InMemoryDocumentRepository(DocumentRepository):
    def __init__(self) -> None:
        self._by_session: dict[str, dict[str, Document]] = {}

    async def add(self, document: Document) -> None:
        self._by_session.setdefault(document.session_id, {})[document.id] = document

    async def get(self, session_id: str, document_id: str) -> Document | None:
        return self._by_session.get(session_id, {}).get(document_id)

    async def list_for_session(self, session_id: str) -> list[Document]:
        docs = self._by_session.get(session_id, {}).values()
        return sorted(docs, key=lambda d: d.created_at)

    async def delete(self, session_id: str, document_id: str) -> None:
        self._by_session.get(session_id, {}).pop(document_id, None)

    async def delete_for_session(self, session_id: str) -> None:
        self._by_session.pop(session_id, None)
