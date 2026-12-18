from app.rag.answers import NOT_FOUND, Hit, extractive_answer
from app.rag.embeddings import hashing_embed
from app.services.sample_site import load_sample_pages


def _cosine(a: list[float], b: list[float]) -> float:
    return sum(x * y for x, y in zip(a, b, strict=True))


def test_related_page_embeds_closer_than_an_unrelated_one():
    price = hashing_embed("The MS-200 moisture meter costs $640.", 384)
    question = hashing_embed("What does the MS-200 moisture meter cost?", 384)
    hours = hashing_embed("Support is open weekdays from 8am to 5pm Central Time.", 384)
    assert _cosine(price, question) > _cosine(hours, question)


def test_sample_pages_answer_the_obvious_questions():
    hits = []
    for page in load_sample_pages():
        hits.append(
            Hit(
                number=len(hits) + 1,
                title=page.title,
                url=page.url,
                text=f"{page.title}.\n\n{page.text}",
                score=1,
            )
        )

    price = extractive_answer("What does the MS-200 cost?", hits)
    assert "$640" in price.text
    assert price.sources[0].url.endswith("/products")

    ship = extractive_answer("Do you ship outside the US?", hits)
    assert "DHL" in ship.text
    assert ship.sources[0].url.endswith("/shipping")

    warranty = extractive_answer("How long is the warranty?", hits)
    assert "2 years" in warranty.text

    hours = extractive_answer("When is support open?", hits)
    assert "8am" in hours.text

    missing = extractive_answer("Do you sell espresso machines?", hits)
    assert missing.text == NOT_FOUND
    assert missing.sources == []
