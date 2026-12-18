from __future__ import annotations

import hashlib
from dataclasses import dataclass
from datetime import UTC, datetime

from sqlalchemy.orm import Session

from app.core.config import Settings
from app.models import Page, Passage, Site
from app.rag.chunking import chunk_page
from app.rag.crawl import IndexedPage
from app.rag.embeddings import embed_documents


@dataclass
class SyncStats:
    seen: int
    changed: int


def sync_pages(db: Session, site: Site, pages: list[IndexedPage], settings: Settings) -> SyncStats:
    existing = {page.url: page for page in site.pages}
    incoming = {page.url for page in pages}

    changed: list[tuple[IndexedPage, str, list[str]]] = []
    for page in pages:
        digest = hashlib.sha256(page.text.encode()).hexdigest()
        current = existing.get(page.url)
        if current is not None and current.content_hash == digest:
            continue
        chunks = chunk_page(page.title, page.text, settings)
        changed.append((page, digest, chunks))

    flat_chunks = [chunk for _page, _digest, chunks in changed for chunk in chunks]
    vectors = embed_documents(flat_chunks, settings)
    cursor = 0

    for url, row in list(existing.items()):
        if url not in incoming:
            db.delete(row)

    now = datetime.now(UTC)
    for page, digest, chunks in changed:
        row = existing.get(page.url)
        if row is None:
            row = Page(site_id=site.id, url=page.url)
            db.add(row)
        else:
            for passage in list(row.passages):
                db.delete(passage)
        row.title = page.title
        row.content_hash = digest
        row.status_code = page.status_code
        row.word_count = len(page.text.split())
        row.fetched_at = now
        db.flush()
        page_vectors = vectors[cursor : cursor + len(chunks)]
        cursor += len(chunks)
        for ordinal, (chunk, vector) in enumerate(zip(chunks, page_vectors, strict=True)):
            db.add(
                Passage(
                    site_id=site.id,
                    page_id=row.id,
                    ordinal=ordinal,
                    body=chunk,
                    embedding=vector,
                )
            )

    site.page_count = len(pages)
    return SyncStats(seen=len(pages), changed=len(changed))
