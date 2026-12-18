from __future__ import annotations

from dataclasses import dataclass
from urllib.parse import urljoin

from bs4 import BeautifulSoup

from app.rag.urls import normalize_url


@dataclass
class ParsedHtml:
    title: str
    text: str
    links: list[str]
    noindex: bool


def parse_html(html: str, page_url: str) -> ParsedHtml:
    soup = BeautifulSoup(html, "html.parser")
    base_tag = soup.find("base", href=True)
    base = urljoin(page_url, base_tag["href"]) if base_tag else page_url

    links: list[str] = []
    seen: set[str] = set()
    for anchor in soup.find_all("a", href=True):
        href = anchor["href"].strip()
        if not href or href.startswith(("#", "mailto:", "tel:", "javascript:")):
            continue
        normalized = normalize_url(urljoin(base, href))
        if normalized and normalized not in seen:
            seen.add(normalized)
            links.append(normalized)

    noindex = False
    for meta in soup.find_all("meta"):
        name = (meta.get("name") or meta.get("property") or "").lower()
        if name == "robots" and "noindex" in (meta.get("content") or "").lower():
            noindex = True

    for tag in soup(["script", "style", "noscript", "svg", "iframe", "form"]):
        tag.decompose()

    title = ""
    if soup.title and soup.title.string:
        title = " ".join(soup.title.string.split())

    root = soup.find("main") or soup.find("article") or soup.body or soup
    for tag in root.find_all(["nav", "footer", "header", "aside"]):
        tag.decompose()

    if not title:
        heading = root.find(["h1", "h2"])
        if heading:
            title = " ".join(heading.get_text(" ", strip=True).split())

    lines: list[str] = []
    for el in root.find_all(["h1", "h2", "h3", "p", "li"]):
        text = " ".join(el.get_text(" ", strip=True).split())
        if len(text) < 2:
            continue
        if el.name == "h1":
            lines.append(f"# {text}")
        elif el.name == "h2":
            lines.append(f"## {text}")
        elif el.name == "h3":
            lines.append(f"### {text}")
        elif el.name == "li":
            lines.append(f"- {text}")
        else:
            lines.append(text)

    if not lines:
        fallback = " ".join(root.get_text(" ", strip=True).split())
        if fallback:
            lines.append(fallback)

    return ParsedHtml(title=title, text="\n\n".join(lines), links=links, noindex=noindex)
