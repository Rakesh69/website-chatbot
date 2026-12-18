from app.core.config import Settings
from app.rag.chunking import chunk_page

SETTINGS = Settings(_env_file=None, jwt_secret="k" * 40, chunk_size=200, chunk_overlap=20)


def test_short_pages_become_one_chunk_with_the_title():
    chunks = chunk_page("Warranty", "Two years on parts.", SETTINGS)
    assert chunks == ["Warranty.\n\nTwo years on parts."]


def test_long_pages_are_split_and_each_chunk_keeps_the_title():
    text = "\n\n".join(f"Paragraph {i} " + "word " * 30 for i in range(6))
    chunks = chunk_page("Guide", text, SETTINGS)
    assert len(chunks) > 1
    assert all(chunk.startswith("Guide.\n\n") for chunk in chunks)


def test_empty_text_yields_no_chunks():
    assert chunk_page("Empty", "   ", SETTINGS) == []


def test_missing_title_adds_no_prefix():
    assert chunk_page("", "Plain body text.", SETTINGS) == ["Plain body text."]
