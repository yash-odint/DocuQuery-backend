from abc import ABC, abstractmethod
from datetime import datetime

from app.domain.models import Document, Session


class SessionRepository(ABC):
    @abstractmethod
    async def add(self, session: Session) -> None: ...

    @abstractmethod
    async def get(self, session_id: str) -> Session | None: ...

    @abstractmethod
    async def update(self, session: Session) -> None: ...

    @abstractmethod
    async def delete(self, session_id: str) -> None: ...

    @abstractmethod
    async def list_expired(self, now: datetime) -> list[Session]: ...


class DocumentRepository(ABC):
    @abstractmethod
    async def add(self, document: Document) -> None: ...

    @abstractmethod
    async def get(self, session_id: str, document_id: str) -> Document | None: ...

    @abstractmethod
    async def list_for_session(self, session_id: str) -> list[Document]: ...

    @abstractmethod
    async def delete(self, session_id: str, document_id: str) -> None: ...

    @abstractmethod
    async def delete_for_session(self, session_id: str) -> None: ...
