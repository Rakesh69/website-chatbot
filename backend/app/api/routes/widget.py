from __future__ import annotations

import time
from collections import defaultdict, deque

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.database import get_db
from app.core.errors import RateLimited
from app.rag.answers import source_payload
from app.schemas.io import AskIn, AskOut, SourceOut, WidgetOut
from app.services import chat as chat_service
from app.services import sites as site_service

router = APIRouter(prefix="/widget", tags=["widget"])

_hits: dict[str, deque[float]] = defaultdict(deque)
_MAX_TRACKED_KEYS = 5000


def _allow(public_key: str, limit: int) -> None:
    now = time.monotonic()
    # Drop stale buckets so the in-memory map cannot grow forever.
    if len(_hits) > _MAX_TRACKED_KEYS:
        stale = [key for key, bucket in _hits.items() if not bucket or now - bucket[-1] > 60]
        for key in stale[: max(1, len(stale) // 2)]:
            _hits.pop(key, None)
    bucket = _hits[public_key]
    while bucket and now - bucket[0] > 60:
        bucket.popleft()
    if len(bucket) >= limit:
        raise RateLimited("Too many messages. Try again in a minute.")
    bucket.append(now)


@router.get("/{public_key}", response_model=WidgetOut)
def widget_config(public_key: str, db: Session = Depends(get_db)) -> WidgetOut:
    site = site_service.get_site_by_key(db, public_key)
    return WidgetOut(
        bot_name=site.bot_name,
        greeting=site.greeting,
        accent=site.accent,
        suggestions=list(site.suggestions or []),
        site_name=site.name,
    )


@router.post("/{public_key}/messages", response_model=AskOut)
def widget_message(public_key: str, payload: AskIn, db: Session = Depends(get_db)) -> AskOut:
    settings = get_settings()
    site = site_service.get_site_by_key(db, public_key)
    _allow(public_key, settings.widget_rate_limit)
    conversation, draft = chat_service.ask(
        db, site, payload.message, payload.conversation_id, settings
    )
    return AskOut(
        conversation_id=conversation.id,
        answer=draft.text,
        sources=[SourceOut(**item) for item in source_payload(draft.sources)],
    )
