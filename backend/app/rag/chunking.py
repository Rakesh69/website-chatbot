from __future__ import annotations

from langchain_text_splitters import RecursiveCharacterTextSplitter

from app.core.config import Settings


def chunk_page(title: str, text: str, settings: Settings) -> list[str]:
    splitter = RecursiveCharacterTextSplitter(
        chunk_size=settings.chunk_size,
        chunk_overlap=settings.chunk_overlap,
        separators=["\n## ", "\n# ", "\n\n", "\n", ". ", " "],
    )
    pieces = [piece.strip() for piece in splitter.split_text(text) if piece.strip()]
    if not pieces and text.strip():
        pieces = [text.strip()]
    # A trailing period keeps the title from being glued onto the first sentence.
    prefix = f"{title}.\n\n" if title else ""
    return [prefix + piece for piece in pieces]
