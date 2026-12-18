from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, BackgroundTasks, Depends
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.deps import current_user
from app.core.config import get_settings
from app.core.database import get_db
from app.core.errors import ConflictError
from app.models import Page, User
from app.schemas.io import (
    ConversationDetail,
    ConversationOut,
    CrawlOut,
    MessageOut,
    PageOut,
    SiteIn,
    SiteOut,
    SitePatch,
)
from app.services import chat as chat_service
from app.services import sites as site_service
from app.services.crawler import run_crawl
from app.services.sample_site import index_sample_site

router = APIRouter(prefix="/sites", tags=["sites"])


@router.get("", response_model=list[SiteOut])
def list_sites(
    user: Annotated[User, Depends(current_user)],
    db: Session = Depends(get_db),
) -> list:
    return site_service.list_sites(db, user)


@router.post("", response_model=SiteOut, status_code=201)
def create_site(
    payload: SiteIn,
    user: Annotated[User, Depends(current_user)],
    db: Session = Depends(get_db),
) -> SiteOut:
    site = site_service.create_site(
        db,
        user,
        name=payload.name,
        start_url=payload.start_url,
        max_pages=payload.max_pages,
        max_depth=payload.max_depth,
        settings=get_settings(),
    )
    return SiteOut.model_validate(site)


@router.post("/sample", response_model=SiteOut)
def load_sample(
    user: Annotated[User, Depends(current_user)],
    db: Session = Depends(get_db),
) -> SiteOut:
    site = index_sample_site(db, user, get_settings())
    return SiteOut.model_validate(site)


@router.get("/{site_id}", response_model=SiteOut)
def read_site(
    site_id: int,
    user: Annotated[User, Depends(current_user)],
    db: Session = Depends(get_db),
) -> SiteOut:
    return SiteOut.model_validate(site_service.get_owned_site(db, user, site_id))


@router.patch("/{site_id}", response_model=SiteOut)
def patch_site(
    site_id: int,
    payload: SitePatch,
    user: Annotated[User, Depends(current_user)],
    db: Session = Depends(get_db),
) -> SiteOut:
    site = site_service.get_owned_site(db, user, site_id)
    updated = site_service.update_site(db, site, payload.model_dump(exclude_unset=True))
    return SiteOut.model_validate(updated)


@router.delete("/{site_id}", status_code=204)
def remove_site(
    site_id: int,
    user: Annotated[User, Depends(current_user)],
    db: Session = Depends(get_db),
) -> None:
    site = site_service.get_owned_site(db, user, site_id)
    site_service.delete_site(db, site)


@router.post("/{site_id}/crawl", status_code=202)
def start_crawl(
    site_id: int,
    background: BackgroundTasks,
    user: Annotated[User, Depends(current_user)],
    db: Session = Depends(get_db),
) -> dict[str, str]:
    site = site_service.get_owned_site(db, user, site_id)
    if site.status == "crawling":
        raise ConflictError("A crawl is already running for this site.")
    site.status = "crawling"
    site.last_error = None
    db.commit()
    background.add_task(run_crawl, site.id)
    return {"status": "crawling"}


@router.get("/{site_id}/pages", response_model=list[PageOut])
def list_pages(
    site_id: int,
    user: Annotated[User, Depends(current_user)],
    db: Session = Depends(get_db),
) -> list[Page]:
    site = site_service.get_owned_site(db, user, site_id)
    return list(db.scalars(select(Page).where(Page.site_id == site.id).order_by(Page.url)))


@router.get("/{site_id}/crawls", response_model=list[CrawlOut])
def list_crawls(
    site_id: int,
    user: Annotated[User, Depends(current_user)],
    db: Session = Depends(get_db),
) -> list:
    site = site_service.get_owned_site(db, user, site_id)
    return site_service.recent_crawls(db, site)


@router.get("/{site_id}/conversations", response_model=list[ConversationOut])
def list_conversations(
    site_id: int,
    user: Annotated[User, Depends(current_user)],
    db: Session = Depends(get_db),
) -> list[dict]:
    site = site_service.get_owned_site(db, user, site_id)
    return chat_service.list_conversations(db, site)


@router.get("/{site_id}/conversations/{conversation_id}", response_model=ConversationDetail)
def read_conversation(
    site_id: int,
    conversation_id: int,
    user: Annotated[User, Depends(current_user)],
    db: Session = Depends(get_db),
) -> ConversationDetail:
    site = site_service.get_owned_site(db, user, site_id)
    conversation = chat_service.get_conversation(db, site, conversation_id)
    return ConversationDetail(
        id=conversation.id,
        started_at=conversation.started_at,
        messages=[MessageOut.model_validate(message) for message in conversation.messages],
    )
