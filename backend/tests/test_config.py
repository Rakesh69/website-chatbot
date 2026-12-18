import pytest
from pydantic import ValidationError

from app.core.config import Settings


def make(**overrides):
    base = {"jwt_secret": "x" * 40, "environment": "development"}
    return Settings(_env_file=None, **{**base, **overrides})


def test_database_url_gets_the_psycopg_driver():
    assert make(database_url="postgresql://u:p@h/db").database_url.startswith(
        "postgresql+psycopg://"
    )
    assert make(database_url="postgres://u:p@h/db").database_url.startswith(
        "postgresql+psycopg://"
    )


def test_overlap_must_be_smaller_than_chunk_size():
    with pytest.raises(ValidationError, match="CHUNK_OVERLAP"):
        make(chunk_size=100, chunk_overlap=100)


@pytest.mark.parametrize("secret", ["change-me-in-production", "secret", "short"])
def test_production_rejects_weak_jwt_secrets(secret):
    with pytest.raises(ValidationError, match="JWT_SECRET"):
        make(environment="production", jwt_secret=secret)


def test_production_accepts_a_long_random_secret():
    assert make(environment="production").environment == "production"


def test_openai_embeddings_stay_at_384_dimensions():
    with pytest.raises(ValidationError, match="EMBEDDING_DIMENSIONS"):
        make(embedding_provider="openai", embedding_dimensions=1536)
