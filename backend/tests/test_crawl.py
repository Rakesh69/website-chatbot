import pytest

from app.core.errors import CrawlFailed
from app.rag.crawl import Fetched, walk

HOME = """
<html><head><title>Home</title></head>
<body><main>
  <p>Welcome to the workshop, where we still answer the phone.</p>
  <a href="/about">About</a>
  <a href="/secret">Secret</a>
  <a href="https://other.test/nope">Elsewhere</a>
  <a href="/files/manual.pdf">Manual</a>
</main></body></html>
"""

ABOUT = """
<html><head><title>About</title></head>
<body><main>
  <p>The workshop has been on the same block since 1998 and still is.</p>
</main></body></html>
"""

SECRET = """
<html><head>
  <title>Secret</title>
  <meta name="robots" content="noindex" />
</head>
<body><main><p>This page should never be stored in the index at all.</p></main></body>
</html>
"""


def test_walk_stays_on_host_and_skips_noindex():
    pages = {
        "https://example.com/": HOME,
        "https://example.com/about": ABOUT,
        "https://example.com/secret": SECRET,
    }

    def fetch(url: str) -> Fetched | None:
        body = pages.get(url)
        if body is None:
            return None
        return Fetched(status=200, body=body, final_url=url)

    found = walk("https://example.com/", fetch, max_pages=10, max_depth=2)
    assert [page.url for page in found] == [
        "https://example.com/",
        "https://example.com/about",
    ]


def test_missing_start_url_is_a_clear_error():
    with pytest.raises(CrawlFailed, match="start URL"):
        walk("https://example.com/", lambda _url: None, max_pages=5, max_depth=1)


def _settings(**overrides):
    from app.core.config import Settings

    return Settings(crawl_allow_private=True, **overrides)


def test_live_fetcher_stops_reading_at_the_byte_cap():
    import httpx

    from app.rag.crawl import live_fetcher

    page = "<html><body><p>" + "x" * 50_000 + "</p></body></html>"
    transport = httpx.MockTransport(
        lambda request: httpx.Response(200, text=page, headers={"content-type": "text/html"})
    )
    fetch, close = live_fetcher(_settings(crawl_max_bytes=2000), transport)
    result = fetch("http://example.test/")
    close()
    assert result is not None
    assert len(result.body.encode()) == 2000


def test_live_fetcher_follows_redirects_and_skips_non_html():
    import httpx

    from app.rag.crawl import live_fetcher

    def handler(request: httpx.Request) -> httpx.Response:
        if request.url.path == "/old":
            return httpx.Response(301, headers={"location": "/new"})
        if request.url.path == "/new":
            return httpx.Response(200, text="<p>hi</p>", headers={"content-type": "text/html"})
        return httpx.Response(200, content=b"%PDF", headers={"content-type": "application/pdf"})

    fetch, close = live_fetcher(_settings(), httpx.MockTransport(handler))
    moved = fetch("http://example.test/old")
    assert moved is not None and moved.final_url.endswith("/new")
    assert fetch("http://example.test/doc") is None
    close()
