from app.rag.html_text import parse_html

PAGE = """
<html><head><title> Shipping   rates </title>
<meta name="robots" content="index, follow"></head>
<body>
<header><a href="/hidden-nav">Menu</a></header>
<main>
  <h1>Shipping</h1>
  <p>Orders leave the warehouse in two business days.</p>
  <ul><li>Ground</li><li>Air</li></ul>
  <script>window.secret = "no";</script>
  <form><p>Newsletter signup field text</p></form>
  <a href="/returns?utm_source=mail#top">Returns</a>
  <a href="mailto:hi@example.test">Mail</a>
  <a href="javascript:void(0)">Nope</a>
  <a href="/returns">Returns again</a>
</main>
<footer><p>Footer boilerplate</p></footer>
</body></html>
"""


def test_title_is_collapsed_and_boilerplate_is_dropped():
    parsed = parse_html(PAGE, "https://example.test/shipping")
    assert parsed.title == "Shipping rates"
    assert "# Shipping" in parsed.text
    assert "- Ground" in parsed.text
    for dropped in ("window.secret", "Newsletter", "Footer boilerplate", "Menu"):
        assert dropped not in parsed.text


def test_links_are_normalized_and_deduplicated():
    parsed = parse_html(PAGE, "https://example.test/shipping")
    # Nav links still count for crawling even though nav text is not indexed.
    assert parsed.links == [
        "https://example.test/hidden-nav",
        "https://example.test/returns",
    ]


def test_noindex_pages_are_flagged():
    html = (
        '<html><head><meta name="robots" content="NOINDEX"></head>'
        "<body><p>hi there</p></body></html>"
    )
    assert parse_html(html, "https://example.test/").noindex


def test_base_tag_changes_how_links_resolve():
    html = (
        '<html><head><base href="https://example.test/docs/"></head>'
        '<body><a href="intro">x</a></body></html>'
    )
    assert parse_html(html, "https://example.test/").links == ["https://example.test/docs/intro"]


def test_title_falls_back_to_the_first_heading():
    html = "<main><h2>Warranty terms</h2><p>Two years on parts.</p></main>"
    assert parse_html(html, "https://example.test/").title == "Warranty terms"
