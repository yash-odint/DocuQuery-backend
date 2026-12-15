"""Recursive character chunker.

Splits on the coarsest separator that keeps pieces under `chunk_size`
(paragraph → line → sentence → word → character), then greedily merges pieces
back into chunks, carrying roughly `chunk_overlap` characters of trailing context
into the next chunk so ideas that straddle a boundary are not lost.
"""

from dataclasses import dataclass

from app.domain.models import PageText

DEFAULT_SEPARATORS = ("\n\n", "\n", ". ", " ", "")


@dataclass(frozen=True)
class TextChunk:
    page_number: int
    text: str


class RecursiveChunker:
    def __init__(
        self,
        chunk_size: int,
        chunk_overlap: int,
        separators: tuple[str, ...] = DEFAULT_SEPARATORS,
    ) -> None:
        if chunk_size <= 0:
            raise ValueError("chunk_size must be positive")
        if not 0 <= chunk_overlap < chunk_size:
            raise ValueError("chunk_overlap must be >= 0 and < chunk_size")
        self.chunk_size = chunk_size
        self.chunk_overlap = chunk_overlap
        self.separators = separators

    def chunk_pages(self, pages: list[PageText]) -> list[TextChunk]:
        """Chunk each page independently so every chunk has an exact page number."""
        return [
            TextChunk(page_number=page.page_number, text=text)
            for page in pages
            for text in self.split_text(page.text)
        ]

    def split_text(self, text: str) -> list[str]:
        return [c for c in (s.strip() for s in self._split(text, self.separators)) if c]

    # -- internals ---------------------------------------------------------

    def _split(self, text: str, separators: tuple[str, ...]) -> list[str]:
        separator, remaining = "", ()
        for i, sep in enumerate(separators):
            if sep == "" or sep in text:
                separator, remaining = sep, separators[i + 1 :]
                break

        pieces = text.split(separator) if separator else list(text)

        chunks: list[str] = []
        small: list[str] = []
        for piece in pieces:
            if len(piece) <= self.chunk_size:
                small.append(piece)
                continue
            if small:
                chunks.extend(self._merge(small, separator))
                small = []
            if remaining:
                chunks.extend(self._split(piece, remaining))
            else:
                chunks.append(piece)
        if small:
            chunks.extend(self._merge(small, separator))
        return chunks

    def _merge(self, pieces: list[str], separator: str) -> list[str]:
        sep_len = len(separator)
        chunks: list[str] = []
        window: list[str] = []
        length = 0  # length of separator.join(window)

        for piece in pieces:
            added = len(piece) + (sep_len if window else 0)
            if window and length + added > self.chunk_size:
                chunks.append(separator.join(window))
                # Drop from the front until only ~overlap remains and the new piece fits.
                while window and (
                    length > self.chunk_overlap or length + len(piece) + sep_len > self.chunk_size
                ):
                    length -= len(window[0]) + (sep_len if len(window) > 1 else 0)
                    window.pop(0)
                added = len(piece) + (sep_len if window else 0)
            window.append(piece)
            length += added

        if window:
            chunks.append(separator.join(window))
        return chunks
