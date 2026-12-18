from __future__ import annotations

from fastapi import APIRouter, Depends, Request
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.database import get_db
from app.core.ratelimit import RateLimiter
from app.rag.answers import source_payload
from app.schemas.io import AskIn, AskOut, SourceOut, WidgetOut
from app.services import chat as chat_service
from app.services import sites as site_service

router = APIRouter(prefix="/widget", tags=["widget"])

limiter = RateLimiter()


def client_ip(request: Request) -> str:
    # Behind a proxy this is the proxy address. X-Forwarded-For is not trusted here.
    return request.client.host if request.client else "unknown"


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
def widget_message(
    public_key: str, payload: AskIn, request: Request, db: Session = Depends(get_db)
) -> AskOut:
    settings = get_settings()
    site = site_service.get_site_by_key(db, public_key)
    limiter.check(
        f"{public_key}:{client_ip(request)}",
        settings.widget_rate_limit,
        "Too many messages. Try again in a minute.",
    )
    conversation, draft = chat_service.ask(
        db, site, payload.message, payload.conversation_id, settings
    )
    return AskOut(
        conversation_id=conversation.id,
        answer=draft.text,
        sources=[SourceOut(**item) for item in source_payload(draft.sources)],
    )
