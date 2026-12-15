import pytest

from app.core.exceptions import (
    DocumentParseError,
    EmptyDocumentError,
    UnsupportedFileTypeError,
)
from app.domain.models import PageText
from app.parsers.base import Parser
from app.parsers.pdf import PdfParser
from app.parsers.registry import ParserRegistry, default_registry
from app.parsers.txt import TxtParser, decode_text

# --- TXT ------------------------------------------------------------------


@pytest.mark.parametrize(
    ("data", "expected"),
    [
        ("café".encode(), "café"),
        (b"\xef\xbb\xbfhello", "hello"),  # UTF-8 BOM stripped
        ("café".encode("utf-16"), "café"),  # UTF-16 with BOM
        ("café – “quoted”".encode("cp1252"), "café – “quoted”"),  # Windows legacy
    ],
)
def test_decode_text_handles_common_encodings(data: bytes, expected: str):
    assert decode_text(data) == expected


def test_txt_parser_returns_single_page_with_normalised_newlines():
    pages = TxtParser().parse(b"line one\r\nline two\rline three", "notes.txt")

    assert pages == [PageText(page_number=1, text="line one\nline two\nline three")]


def test_txt_parser_rejects_whitespace_only_file():
    with pytest.raises(EmptyDocumentError):
        TxtParser().parse(b"  \n\t ", "blank.txt")


# --- PDF ------------------------------------------------------------------


def test_pdf_parser_extracts_text_per_page_and_skips_blank_pages(make_pdf):
    data = make_pdf(["First page text", "", "Third page text"])

    pages = PdfParser().parse(data, "doc.pdf")

    assert [p.page_number for p in pages] == [1, 3]
    assert "First page text" in pages[0].text
    assert "Third page text" in pages[1].text


def test_pdf_with_no_text_raises_empty_document(make_pdf):
    with pytest.raises(EmptyDocumentError, match="Scanned"):
        PdfParser().parse(make_pdf([""]), "scan.pdf")


def test_garbage_pdf_raises_parse_error():
    with pytest.raises(DocumentParseError):
        PdfParser().parse(b"this is not a pdf", "fake.pdf")


# --- Registry -------------------------------------------------------------


@pytest.mark.parametrize(
    ("filename", "parser_type"),
    [("a.txt", TxtParser), ("A.TXT", TxtParser), ("x.md", TxtParser), ("r.pdf", PdfParser)],
)
def test_registry_selects_parser_by_extension(filename: str, parser_type: type):
    assert isinstance(default_registry().get_for(filename), parser_type)


@pytest.mark.parametrize("filename", ["sheet.csv", "photo.png", "README"])
def test_registry_rejects_unsupported_types(filename: str):
    with pytest.raises(UnsupportedFileTypeError) as exc_info:
        default_registry().get_for(filename)

    assert exc_info.value.status_code == 415


def test_new_format_is_added_by_registering_a_class():
    class CsvParser(Parser):
        extensions = (".csv",)

        def parse(self, data: bytes, filename: str) -> list[PageText]:
            return [PageText(1, data.decode())]

    registry = ParserRegistry()
    registry.register(CsvParser())

    assert registry.get_for("data.csv").parse(b"a,b", "data.csv")[0].text == "a,b"
