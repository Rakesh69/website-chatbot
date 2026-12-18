from __future__ import annotations

import logging
from datetime import UTC, datetime

from app.core.config import get_settings
from app.core.database import SessionLocal
from app.core.errors import CrawlFailed
from app.models import CrawlRun, Site
from app.rag.crawl import live_fetcher, walk
from app.services.indexing import sync_pages

logger = logging.getLogger(__name__)


def run_crawl(site_id: int) -> None:
    settings = get_settings()
    with SessionLocal() as db:
        site = db.get(Site, site_id)
        if site is None:
            return
        run = CrawlRun(site_id=site.id, status="running", pages_seen=0, pages_changed=0)
        site.status = "crawling"
        site.last_error = None
        db.add(run)
        db.commit()
        run_id = run.id
        start_url = site.start_url
        max_pages = site.max_pages
        max_depth = site.max_depth

    fetch, close = live_fetcher(settings)
    try:
        pages = walk(start_url, fetch, max_pages=max_pages, max_depth=max_depth)
        with SessionLocal() as db:
            site = db.get(Site, site_id)
            if site is None:
                return
            stats = sync_pages(db, site, pages, settings)
            site.status = "ready"
            site.last_error = None
            site.last_crawled_at = datetime.now(UTC)
            run = db.get(CrawlRun, run_id)
            if run is not None:
                run.status = "finished"
                run.finished_at = datetime.now(UTC)
                run.pages_seen = stats.seen
                run.pages_changed = stats.changed
                run.note = f"{stats.seen} pages, {stats.changed} updated"
            db.commit()
        logger.info("crawl finished site=%s pages=%s", site_id, len(pages))
    except CrawlFailed as exc:
        _mark_failed(site_id, run_id, exc.message)
    except Exception:
        logger.exception("crawl failed site=%s", site_id)
        _mark_failed(site_id, run_id, "Crawl failed before it could finish.")
    finally:
        close()


def _mark_failed(site_id: int, run_id: int, message: str) -> None:
    with SessionLocal() as db:
        site = db.get(Site, site_id)
        if site is not None:
            site.status = "error"
            site.last_error = message[:500]
        run = db.get(CrawlRun, run_id)
        if run is not None:
            run.status = "failed"
            run.finished_at = datetime.now(UTC)
            run.note = message[:500]
        db.commit()
