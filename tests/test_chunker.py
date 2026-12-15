import pytest

from app.domain.models import PageText
from app.ingestion.chunker import RecursiveChunker


def test_short_text_is_a_single_chunk():
    assert RecursiveChunker(100, 20).split_text("Just one sentence.") == ["Just one sentence."]


def test_chunks_never_exceed_chunk_size():
    text = " ".join(f"word{i}" for i in range(500))

    chunks = RecursiveChunker(chunk_size=120, chunk_overlap=30).split_text(text)

    assert len(chunks) > 1
    assert all(len(c) <= 120 for c in chunks)


def test_consecutive_chunks_overlap():
    text = " ".join(f"w{i:03d}" for i in range(200))

    chunks = RecursiveChunker(chunk_size=100, chunk_overlap=30).split_text(text)

    for prev, nxt in zip(chunks, chunks[1:], strict=False):
        assert nxt.split()[0] in prev.split(), "next chunk should start inside previous"


def test_zero_overlap_loses_no_words_and_repeats_none():
    words = [f"w{i}" for i in range(300)]

    chunks = RecursiveChunker(chunk_size=80, chunk_overlap=0).split_text(" ".join(words))

    assert [w for c in chunks for w in c.split()] == words


def test_prefers_paragraph_boundaries():
    para1 = "Alpha " * 10
    para2 = "Beta " * 10
    text = f"{para1.strip()}\n\n{para2.strip()}"

    chunks = RecursiveChunker(chunk_size=70, chunk_overlap=0).split_text(text)

    assert chunks == [para1.strip(), para2.strip()]


def test_unbroken_text_falls_back_to_characters():
    chunks = RecursiveChunker(chunk_size=10, chunk_overlap=2).split_text("x" * 35)

    assert all(len(c) <= 10 for c in chunks)
    assert "".join(chunks).count("x") >= 35


def test_chunk_pages_keeps_page_numbers():
    pages = [PageText(1, "Page one text."), PageText(4, "Page four text.")]

    chunks = RecursiveChunker(100, 10).chunk_pages(pages)

    assert [(c.page_number, c.text) for c in chunks] == [
        (1, "Page one text."),
        (4, "Page four text."),
    ]


@pytest.mark.parametrize(("size", "overlap"), [(0, 0), (100, 100), (100, -1)])
def test_invalid_parameters_raise(size: int, overlap: int):
    with pytest.raises(ValueError):
        RecursiveChunker(size, overlap)
