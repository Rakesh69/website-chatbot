from __future__ import annotations

from collections import deque
from collections.abc import Callable
from dataclasses import dataclass
from urllib.parse import urljoin, urlsplit

import httpx

from app.core.config import Settings
from app.core.errors import CrawlFailed, ValidationFailed
from app.rag.html_text import parse_html
from app.rag.urls import check_public_url, normalize_url


@dataclass
class Fetched:
    status: int
    body: str
    final_url: str


@dataclass
class IndexedPage:
    url: str
    title: str
    text: str
    status_code: int


Fetcher = Callable[[str], Fetched | None]


def _same_host(url: str, host: str) -> bool:
    return (urlsplit(url).hostname or "") == host


def walk(start_url: str, fetch: Fetcher, *, max_pages: int, max_depth: int) -> list[IndexedPage]:
    start = normalize_url(start_url)
    if start is None:
        raise CrawlFailed("Enter a public http or https URL.")
    host = urlsplit(start).hostname or ""

    queue: deque[tuple[str, int]] = deque([(start, 0)])
    seen: set[str] = set()
    indexed: list[IndexedPage] = []
    start_missing = False
    fetch_cap = max(max_pages * 3, max_pages)

    while queue and len(indexed) < max_pages and len(seen) < fetch_cap:
        url, depth = queue.popleft()
        if url in seen:
            continue
        seen.add(url)
        fetched = fetch(url)
        if fetched is None:
            if url == start:
                start_missing = True
            continue

        final = normalize_url(fetched.final_url) or url
        if not _same_host(final, host):
            if url == start:
                raise CrawlFailed("The start URL redirected to a different host.")
            continue
        if final != url and final in seen:
            continue
        seen.add(final)

        parsed = parse_html(fetched.body, final)
        if depth < max_depth:
            for link in parsed.links:
                if link in seen or not _same_host(link, host):
                    continue
                queue.append((link, depth + 1))

        if parsed.noindex or len(parsed.text) < 40:
            continue
        indexed.append(
            IndexedPage(
                url=final,
                title=(parsed.title or final)[:300],
                text=parsed.text,
                status_code=fetched.status,
            )
        )

    if not indexed and start_missing:
        raise CrawlFailed("Could not fetch the start URL.")
    if not indexed:
        raise CrawlFailed("The crawl finished without any readable pages.")
    return indexed


def read_capped(response: httpx.Response, limit: int) -> bytes:
    """Read at most `limit` bytes so one oversized page cannot fill memory."""
    chunks: list[bytes] = []
    size = 0
    for chunk in response.iter_bytes():
        chunks.append(chunk)
        size += len(chunk)
        if size >= limit:
            break
    return b"".join(chunks)[:limit]


def live_fetcher(
    settings: Settings, transport: httpx.BaseTransport | None = None
) -> tuple[Fetcher, Callable[[], None]]:
    client = httpx.Client(
        timeout=settings.crawl_timeout_seconds,
        headers={"User-Agent": settings.crawl_user_agent},
        follow_redirects=False,
        transport=transport,
    )

    def fetch(url: str) -> Fetched | None:
        current = url
        for _ in range(5):
            try:
                check_public_url(current, allow_private=settings.crawl_allow_private)
            except ValidationFailed:
                return None
            try:
                with client.stream("GET", current) as response:
                    if response.status_code in (301, 302, 303, 307, 308):
                        location = response.headers.get("location")
                        if not location:
                            return None
                        current = urljoin(current, location)
                        continue
                    if response.status_code >= 400:
                        return None
                    content_type = response.headers.get("content-type", "")
                    if "html" not in content_type.lower():
                        return None
                    raw = read_capped(response, settings.crawl_max_bytes)
                    encoding = response.encoding or "utf-8"
                    return Fetched(
                        status=response.status_code,
                        body=raw.decode(encoding, errors="replace"),
                        final_url=str(response.url),
                    )
            except httpx.HTTPError:
                return None
        return None

    return fetch, client.close
