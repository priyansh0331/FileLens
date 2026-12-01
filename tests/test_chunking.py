import pytest

from src.services.chunking_service import chunk_text, clean_text


def test_chunking_preserves_words_and_overlap():
    text = "alpha beta gamma delta epsilon zeta eta theta iota kappa"
    chunks = chunk_text(text, size=22, overlap=7)
    assert len(chunks) > 1
    assert all(not c.startswith(" ") and not c.endswith(" ") for c in chunks)
    assert any(set(a.split()) & set(b.split()) for a, b in zip(chunks, chunks[1:]))


def test_cleaning_and_empty_text():
    assert clean_text(" a\t b\r\n\x00c ") == "a b\nc"
    assert chunk_text("   ", 50, 5) == []


def test_bad_overlap_rejected():
    with pytest.raises(ValueError): chunk_text("hello", 10, 10)
