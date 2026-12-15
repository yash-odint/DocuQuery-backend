from app.core.exceptions import EmptyDocumentError
from app.domain.models import PageText
from app.parsers.base import Parser

# Tried in order. utf-8-sig also strips a UTF-8 BOM; cp1252 covers most legacy
# Windows text. latin-1 maps every byte, so decoding can never fail outright.
_FALLBACK_ENCODINGS = ("utf-8-sig", "cp1252", "latin-1")

_UTF16_BOMS = (b"\xff\xfe", b"\xfe\xff")


def decode_text(data: bytes) -> str:
    if data.startswith(_UTF16_BOMS):
        return data.decode("utf-16")
    for encoding in _FALLBACK_ENCODINGS:
        try:
            return data.decode(encoding)
        except UnicodeDecodeError:
            continue
    raise AssertionError("unreachable: latin-1 decodes any byte sequence")


class TxtParser(Parser):
    extensions = (".txt", ".md")

    def parse(self, data: bytes, filename: str) -> list[PageText]:
        text = decode_text(data).replace("\r\n", "\n").replace("\r", "\n")
        if not text.strip():
            raise EmptyDocumentError(f"'{filename}' contains no text.")
        return [PageText(page_number=1, text=text)]
