"""HTTP request/response shapes. Kept separate from domain models on purpose."""

from datetime import datetime

from pydantic import BaseModel, Field

from app.domain.models import Document, Session


class SessionResponse(BaseModel):
    session_token: str
    expires_at: datetime

    @classmethod
    def from_domain(cls, session: Session) -> "SessionResponse":
        return cls(session_token=session.id, expires_at=session.expires_at)


class DocumentResponse(BaseModel):
    id: str
    filename: str
    num_pages: int
    num_chunks: int
    created_at: datetime

    @classmethod
    def from_domain(cls, doc: Document) -> "DocumentResponse":
        return cls(
            id=doc.id,
            filename=doc.filename,
            num_pages=doc.num_pages,
            num_chunks=doc.num_chunks,
            created_at=doc.created_at,
        )


class QueryRequest(BaseModel):
    question: str = Field(min_length=1, max_length=2000)
    top_k: int | None = Field(default=None, ge=1, le=20)


class ErrorResponse(BaseModel):
    error: str
