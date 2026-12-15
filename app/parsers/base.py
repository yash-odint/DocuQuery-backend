from abc import ABC, abstractmethod
from typing import ClassVar

from app.domain.models import PageText


class Parser(ABC):
    """Strategy interface: turns raw file bytes into per-page text.

    Implementations are synchronous and may be CPU-heavy; callers run them in a
    worker thread so the event loop is never blocked.
    """

    #: Lower-case file extensions (with the dot) this parser handles, e.g. (".txt",).
    extensions: ClassVar[tuple[str, ...]] = ()

    @abstractmethod
    def parse(self, data: bytes, filename: str) -> list[PageText]:
        """Return the non-empty pages of the document, in order."""
