import io
import logging

from pypdf import PdfReader
from pypdf.errors import PdfReadError

from app.core.exceptions import DocumentParseError, EmptyDocumentError
from app.domain.models import PageText
from app.parsers.base import Parser

logger = logging.getLogger(__name__)


class PdfParser(Parser):
    """Text-based PDFs only. Scanned/image PDFs yield no text (OCR is deferred)."""

    extensions = (".pdf",)

    def parse(self, data: bytes, filename: str) -> list[PageText]:
        try:
            reader = PdfReader(io.BytesIO(data))
            if reader.is_encrypted:
                raise DocumentParseError(f"'{filename}' is encrypted.")
            pages = [
                PageText(page_number=i, text=text)
                for i, page in enumerate(reader.pages, start=1)
                if (text := (page.extract_text() or "")).strip()
            ]
        except DocumentParseError:
            raise
        except (PdfReadError, ValueError, KeyError) as exc:
            logger.warning("Failed to parse PDF %s: %s", filename, exc)
            raise DocumentParseError(f"'{filename}' is not a readable PDF.") from exc

        if not pages:
            raise EmptyDocumentError(
                f"'{filename}' has no extractable text. Scanned PDFs are not supported yet."
            )
        return pages
