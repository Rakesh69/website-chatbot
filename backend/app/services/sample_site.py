from __future__ import annotations

from datetime import UTC, datetime
from urllib.parse import urlsplit

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.config import SAMPLE_DIR, Settings
from app.models import Site, User
from app.rag.crawl import IndexedPage
from app.rag.html_text import parse_html
from app.services.indexing import sync_pages
from app.services.sites import new_public_key

SAMPLE_ORIGIN = "https://marlow-instruments.example"
SUGGESTIONS = [
    "What does the MS-200 cost?",
    "Do you ship outside the US?",
    "How long is the warranty?",
    "When is support open?",
]


def _page_url(filename: str) -> str:
    stem = filename.removesuffix(".html")
    if stem == "index":
        return SAMPLE_ORIGIN + "/"
    return f"{SAMPLE_ORIGIN}/{stem}"


def load_sample_pages() -> list[IndexedPage]:
    pages: list[IndexedPage] = []
    for path in sorted(SAMPLE_DIR.glob("*.html")):
        parsed = parse_html(path.read_text(encoding="utf-8"), _page_url(path.name))
        pages.append(
            IndexedPage(
                url=_page_url(path.name),
                title=parsed.title or path.stem,
                text=parsed.text,
                status_code=200,
            )
        )
    return pages


def index_sample_site(db: Session, user: User, settings: Settings) -> Site:
    start_url = SAMPLE_ORIGIN + "/"
    site = db.scalar(
        select(Site).where(Site.owner_id == user.id, Site.start_url == start_url)
    )
    if site is None:
        site = Site(
            owner_id=user.id,
            name="Marlow Instruments",
            start_url=start_url,
            host=urlsplit(start_url).hostname or "",
            public_key=new_public_key(),
            bot_name="Marlow",
            greeting=(
                "Ask about products, shipping, warranty, or support. "
                "Answers come from the Marlow Instruments pages."
            ),
            accent="#9a3412",
            suggestions=list(SUGGESTIONS),
            max_pages=25,
            max_depth=2,
            status="idle",
            page_count=0,
        )
        db.add(site)
        db.flush()

    pages = load_sample_pages()
    sync_pages(db, site, pages, settings)
    site.status = "ready"
    site.last_error = None
    site.last_crawled_at = datetime.now(UTC)
    db.commit()
    db.refresh(site)
    return site
