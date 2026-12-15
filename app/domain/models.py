"""Core domain objects. Plain dataclasses: no FastAPI, no Pydantic, no storage concerns."""

import uuid
from dataclasses import dataclass, field
from datetime import datetime, timedelta


def new_id() -> str:
    return uuid.uuid4().hex


@dataclass(frozen=True)
class PageText:
    """Text extracted from one page (TXT files are a single page 1)."""

    page_number: int
    text: str


@dataclass
class Session:
    id: str
    created_at: datetime
    last_seen_at: datetime
    ttl: timedelta

    @property
    def expires_at(self) -> datetime:
        return self.last_seen_at + self.ttl

    def is_expired(self, now: datetime) -> bool:
        return now >= self.expires_at


@dataclass
class Document:
    id: str
    session_id: str
    filename: str
    num_pages: int
    num_chunks: int
    created_at: datetime


@dataclass(frozen=True)
class Chunk:
    id: str
    document_id: str
    session_id: str
    filename: str
    page_number: int
    chunk_index: int
    text: str


@dataclass(frozen=True)
class ScoredChunk:
    chunk: Chunk
    score: float


@dataclass(frozen=True)
class Citation:
    """A numbered source the answer refers to as [n]."""

    number: int
    document_id: str
    filename: str
    page_number: int
    chunk_id: str
    score: float
    snippet: str


@dataclass(frozen=True)
class AnswerEvent:
    """One item in the answer stream: 'citations', 'token', 'done', or 'error'."""

    type: str
    data: dict = field(default_factory=dict)
