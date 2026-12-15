from pathlib import PurePath

from app.core.exceptions import UnsupportedFileTypeError
from app.parsers.base import Parser
from app.parsers.pdf import PdfParser
from app.parsers.txt import TxtParser


class ParserRegistry:
    """Maps file extensions to parsers. Adding a format = registering a new Parser."""

    def __init__(self) -> None:
        self._by_extension: dict[str, Parser] = {}

    def register(self, parser: Parser) -> None:
        for ext in parser.extensions:
            self._by_extension[ext.lower()] = parser

    @property
    def supported_extensions(self) -> list[str]:
        return sorted(self._by_extension)

    def get_for(self, filename: str) -> Parser:
        ext = PurePath(filename).suffix.lower()
        parser = self._by_extension.get(ext)
        if parser is None:
            raise UnsupportedFileTypeError(
                f"Unsupported file type '{ext or filename}'. "
                f"Supported: {', '.join(self.supported_extensions)}"
            )
        return parser


def default_registry() -> ParserRegistry:
    registry = ParserRegistry()
    registry.register(TxtParser())
    registry.register(PdfParser())
    return registry
