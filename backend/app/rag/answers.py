from __future__ import annotations

from dataclasses import dataclass

from app.core.config import Settings
from app.core.errors import ConfigurationError, ProviderError
from app.rag.text import sentences, tokens

NOT_FOUND = "I couldn't find that on this site."


@dataclass
class Hit:
    number: int
    title: str
    url: str
    text: str
    score: float


@dataclass
class Draft:
    text: str
    sources: list[Hit]


def _excerpt(text: str) -> str:
    flat = " ".join(text.split())
    if len(flat) <= 220:
        return flat
    return flat[:217].rstrip() + "..."


def source_payload(hits: list[Hit]) -> list[dict[str, str]]:
    payload = []
    seen: set[str] = set()
    for hit in hits:
        if hit.url in seen:
            continue
        seen.add(hit.url)
        payload.append({"title": hit.title, "url": hit.url, "excerpt": _excerpt(hit.text)})
    return payload


def extractive_answer(question: str, hits: list[Hit]) -> Draft:
    # Word overlap only. "price" will not hit a sentence that says "cost".
    terms = set(tokens(question))
    ranked: list[tuple[int, Hit, str]] = []
    for hit in hits:
        for sentence in sentences(hit.text):
            overlap = len(terms & set(tokens(sentence)))
            ranked.append((overlap, hit, sentence))
    ranked.sort(key=lambda item: item[0], reverse=True)
    if not ranked or ranked[0][0] == 0:
        return Draft(NOT_FOUND, [])

    picked: list[tuple[Hit, str]] = []
    seen: set[str] = set()
    for overlap, hit, sentence in ranked:
        if overlap == 0 or len(picked) == 2:
            break
        if sentence in seen:
            continue
        seen.add(sentence)
        picked.append((hit, sentence))

    text = " ".join(f"{sentence} [{hit.number}]" for hit, sentence in picked)
    sources: list[Hit] = []
    for hit, _sentence in picked:
        if hit not in sources:
            sources.append(hit)
    return Draft(text, sources)


def _prompt(question: str, hits: list[Hit]) -> str:
    blocks = []
    for hit in hits:
        blocks.append(f"[{hit.number}] {hit.title} — {hit.url}\n{hit.text}")
    context = "\n\n".join(blocks)
    return (
        "Answer the question using only the passages below. "
        "If they don't contain the answer, say you couldn't find it on the site. "
        "Cite a passage as [1] or [2] when you use it. Keep the reply under 120 words.\n\n"
        f"{context}\n\nQuestion: {question}"
    )


def llm_answer(question: str, hits: list[Hit], settings: Settings) -> Draft:
    if not settings.openai_api_key:
        raise ConfigurationError("OPENAI_API_KEY is not set.")
    from langchain_core.messages import HumanMessage
    from langchain_openai import ChatOpenAI

    model = ChatOpenAI(
        model=settings.openai_chat_model,
        api_key=settings.openai_api_key,
        temperature=0,
        timeout=settings.llm_timeout_seconds,
    )
    try:
        reply = model.invoke([HumanMessage(content=_prompt(question, hits))])
    except Exception as exc:
        raise ProviderError("The model didn't return an answer.") from exc
    text = str(reply.content).strip() or NOT_FOUND
    return Draft(text, hits)


def draft_answer(question: str, hits: list[Hit], settings: Settings) -> Draft:
    if not hits:
        return Draft(NOT_FOUND, [])
    if settings.llm_provider == "demo":
        return extractive_answer(question, hits)
    return llm_answer(question, hits, settings)
