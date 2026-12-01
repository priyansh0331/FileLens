from __future__ import annotations

import re


def clean_text(text: str) -> str:
    text = text.replace("\x00", "").replace("\r\n", "\n").replace("\r", "\n")
    return re.sub(r"[\t\f\v ]+", " ", text).strip()


def chunk_text(text: str, size: int = 800, overlap: int = 150) -> list[str]:
    if size < 1 or overlap < 0 or overlap >= size:
        raise ValueError("chunk size must be positive and overlap must be between zero and size")
    text = clean_text(text)
    chunks = []
    start = 0
    while start < len(text):
        end = min(start + size, len(text))
        if end < len(text):
            boundary = max(text.rfind(" ", start, end + 1), text.rfind("\n", start, end + 1))
            if boundary > start + int(size * 0.65):
                end = boundary
        piece = text[start:end].strip()
        if piece:
            chunks.append(piece)
        if end >= len(text):
            break
        next_start = max(start + 1, end - overlap)
        # Begin overlap at a word boundary when possible.
        space = text.find(" ", next_start, min(end, next_start + 40))
        start = space + 1 if space >= 0 else next_start
    return chunks


def chunk_pages(pages: list[dict], size: int, overlap: int) -> list[dict]:
    result = []
    for page in pages:
        for text in chunk_text(page["text"], size, overlap):
            result.append({"text": text, "page": page.get("page")})
    return result
