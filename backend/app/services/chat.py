from __future__ import annotations

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.config import Settings
from app.core.errors import NotFoundError, ValidationFailed
from app.models import Conversation, Message, Page, Passage, Site
from app.rag.answers import Draft, Hit, draft_answer, source_payload
from app.rag.embeddings import embed_query

NOT_INDEXED = "This site isn't indexed yet, so I can't answer from it."


def retrieve(db: Session, site_id: int, question: str, settings: Settings) -> list[Hit]:
    vector = embed_query(question, settings)
    distance = Passage.embedding.cosine_distance(vector)
    rows = db.execute(
        select(Passage, Page, distance)
        .join(Page, Page.id == Passage.page_id)
        .where(Passage.site_id == site_id)
        .order_by(distance)
        .limit(settings.retrieval_top_k)
    ).all()
    hits: list[Hit] = []
    for passage, page, dist in rows:
        score = 1 - float(dist)
        if score < settings.min_similarity:
            continue
        hits.append(
            Hit(
                number=len(hits) + 1,
                title=page.title,
                url=page.url,
                text=passage.body,
                score=score,
            )
        )
    return hits


def _store(
    db: Session,
    site: Site,
    question: str,
    draft: Draft,
    conversation_id: int | None,
) -> Conversation:
    conversation: Conversation | None = None
    if conversation_id is not None:
        conversation = db.get(Conversation, conversation_id)
        if conversation is None or conversation.site_id != site.id:
            raise NotFoundError("That conversation doesn't belong to this site.")
    if conversation is None:
        conversation = Conversation(site_id=site.id)
        db.add(conversation)
        db.flush()
    sources = source_payload(draft.sources)
    db.add(Message(conversation_id=conversation.id, role="visitor", body=question, sources=None))
    db.add(
        Message(
            conversation_id=conversation.id, role="assistant", body=draft.text, sources=sources
        )
    )
    db.commit()
    db.refresh(conversation)
    return conversation


def ask(
    db: Session,
    site: Site,
    question: str,
    conversation_id: int | None,
    settings: Settings,
) -> tuple[Conversation, Draft]:
    text = " ".join(question.split())
    if not text:
        raise ValidationFailed("Type a question first.")
    if len(text) > 1000:
        raise ValidationFailed("Keep the question under 1000 characters.")

    if site.page_count == 0:
        draft = Draft(NOT_INDEXED, [])
    else:
        hits = retrieve(db, site.id, text, settings)
        draft = draft_answer(text, hits, settings)

    conversation = _store(db, site, text, draft, conversation_id)
    return conversation, draft


def list_conversations(db: Session, site: Site, limit: int = 20) -> list[dict]:
    conversations = list(
        db.scalars(
            select(Conversation)
            .where(Conversation.site_id == site.id)
            .order_by(Conversation.id.desc())
            .limit(limit)
        )
    )
    previews = []
    for conversation in conversations:
        first = db.scalar(
            select(Message)
            .where(Message.conversation_id == conversation.id, Message.role == "visitor")
            .order_by(Message.id)
        )
        previews.append(
            {
                "id": conversation.id,
                "started_at": conversation.started_at,
                "preview": first.body if first else "(empty)",
            }
        )
    return previews


def get_conversation(db: Session, site: Site, conversation_id: int) -> Conversation:
    conversation = db.get(Conversation, conversation_id)
    if conversation is None or conversation.site_id != site.id:
        raise NotFoundError("Conversation not found.")
    return conversation
