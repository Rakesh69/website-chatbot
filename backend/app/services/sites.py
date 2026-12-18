from __future__ import annotations

import re
import secrets
from urllib.parse import urlsplit

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.config import Settings
from app.core.errors import NotFoundError, ValidationFailed
from app.models import CrawlRun, Site, User
from app.rag.urls import check_public_url

_ACCENT = re.compile(r"^#[0-9a-fA-F]{6}$")
_DEFAULT_GREETING = (
    "Ask something about this site. I'll answer from the pages that have been indexed, "
    "and link the page I used."
)


def new_public_key() -> str:
    return secrets.token_urlsafe(12)


def list_sites(db: Session, user: User) -> list[Site]:
    query = select(Site).where(Site.owner_id == user.id).order_by(Site.created_at.desc())
    return list(db.scalars(query))


def get_owned_site(db: Session, user: User, site_id: int) -> Site:
    site = db.get(Site, site_id)
    if site is None or site.owner_id != user.id:
        raise NotFoundError("Site not found.")
    return site


def get_site_by_key(db: Session, public_key: str) -> Site:
    site = db.scalar(select(Site).where(Site.public_key == public_key))
    if site is None:
        raise NotFoundError("This chat is not available.")
    return site


def create_site(
    db: Session,
    user: User,
    *,
    name: str,
    start_url: str,
    max_pages: int,
    max_depth: int,
    settings: Settings,
) -> Site:
    cleaned = " ".join(name.split())
    if not cleaned:
        raise ValidationFailed("Give the site a name.")
    url = check_public_url(start_url, allow_private=settings.crawl_allow_private)
    host = urlsplit(url).hostname or ""
    site = Site(
        owner_id=user.id,
        name=cleaned[:80],
        start_url=url,
        host=host,
        public_key=new_public_key(),
        bot_name=cleaned[:80],
        greeting=_DEFAULT_GREETING,
        accent="#9a3412",
        suggestions=[],
        max_pages=max_pages,
        max_depth=max_depth,
        status="idle",
        page_count=0,
    )
    db.add(site)
    db.commit()
    db.refresh(site)
    return site


def update_site(db: Session, site: Site, fields: dict) -> Site:
    if "name" in fields:
        cleaned = " ".join(str(fields["name"]).split())
        if not cleaned:
            raise ValidationFailed("Give the site a name.")
        site.name = cleaned[:80]
    if "bot_name" in fields:
        cleaned = " ".join(str(fields["bot_name"]).split())
        if not cleaned:
            raise ValidationFailed("The widget needs a name.")
        site.bot_name = cleaned[:80]
    if "greeting" in fields:
        greeting = str(fields["greeting"]).strip()
        if not greeting:
            raise ValidationFailed("Write a short greeting.")
        if len(greeting) > 400:
            raise ValidationFailed("Keep the greeting under 400 characters.")
        site.greeting = greeting
    if "accent" in fields:
        accent = str(fields["accent"]).strip()
        if not _ACCENT.match(accent):
            raise ValidationFailed("Accent should be a hex color like #9a3412.")
        site.accent = accent.lower()
    if "suggestions" in fields:
        raw = fields["suggestions"]
        if not isinstance(raw, list):
            raise ValidationFailed("Suggestions should be a list of questions.")
        cleaned = []
        for item in raw:
            text = " ".join(str(item).split())
            if not text:
                continue
            if len(text) > 140:
                raise ValidationFailed("Each suggested question should be under 140 characters.")
            cleaned.append(text)
        if len(cleaned) > 4:
            raise ValidationFailed("Keep it to four suggested questions.")
        site.suggestions = cleaned
    if "max_pages" in fields:
        site.max_pages = int(fields["max_pages"])
    if "max_depth" in fields:
        site.max_depth = int(fields["max_depth"])
    db.commit()
    db.refresh(site)
    return site


def delete_site(db: Session, site: Site) -> None:
    db.delete(site)
    db.commit()


def recent_crawls(db: Session, site: Site, limit: int = 8) -> list[CrawlRun]:
    stmt = (
        select(CrawlRun)
        .where(CrawlRun.site_id == site.id)
        .order_by(CrawlRun.id.desc())
        .limit(limit)
    )
    return list(db.scalars(stmt))
