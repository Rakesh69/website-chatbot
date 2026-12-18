from __future__ import annotations

import os

import psycopg
import pytest
from alembic.config import Config
from fastapi.testclient import TestClient
from sqlalchemy import text

from alembic import command
from app.core.config import BACKEND_DIR, get_settings
from app.core.database import engine

_ADMIN_URL = os.environ["DATABASE_URL"].rsplit("/", 1)[0] + "/postgres"
_ADMIN_URL = _ADMIN_URL.replace("+psycopg", "")
_TEST_DB = os.environ["DATABASE_URL"].rsplit("/", 1)[1]


def _postgres_up() -> bool:
    try:
        with psycopg.connect(_ADMIN_URL, connect_timeout=2):
            return True
    except psycopg.OperationalError:
        return False


pytestmark = pytest.mark.skipif(not _postgres_up(), reason="Postgres is not running on 5435")


def _alembic(url: str) -> Config:
    config = Config(str(BACKEND_DIR / "alembic.ini"))
    config.set_main_option("script_location", str(BACKEND_DIR / "alembic"))
    config.cmd_opts = type("Opts", (), {"x": [f"url={url}"]})()
    return config


@pytest.fixture(scope="module")
def client():
    admin = _ADMIN_URL
    with psycopg.connect(admin, autocommit=True) as connection:
        connection.execute(f'DROP DATABASE IF EXISTS "{_TEST_DB}" WITH (FORCE)')
        connection.execute(f'CREATE DATABASE "{_TEST_DB}"')
    command.upgrade(_alembic(get_settings().database_url), "head")
    from app.main import create_app

    with TestClient(create_app()) as test_client:
        yield test_client
    engine.dispose()


def _auth(client: TestClient) -> str:
    response = client.post(
        "/api/auth/register",
        json={"name": "Ada", "email": "ada@example.com", "password": "correct-horse"},
    )
    assert response.status_code == 201, response.text
    return response.json()["token"]


def test_sample_site_answers_with_a_source(client: TestClient):
    token = _auth(client)
    headers = {"Authorization": f"Bearer {token}"}

    created = client.post("/api/sites/sample", headers=headers)
    assert created.status_code == 200, created.text
    site = created.json()
    assert site["page_count"] == 5
    assert site["status"] == "ready"

    pages = client.get(f"/api/sites/{site['id']}/pages", headers=headers)
    assert pages.status_code == 200
    assert len(pages.json()) == 5

    asked = client.post(
        f"/api/widget/{site['public_key']}/messages",
        json={"message": "What does the MS-200 cost?"},
    )
    assert asked.status_code == 200, asked.text
    body = asked.json()
    assert "$640" in body["answer"]
    assert body["sources"][0]["url"].endswith("/products")
    assert body["conversation_id"]

    follow = client.post(
        f"/api/widget/{site['public_key']}/messages",
        json={"message": "When is support open?", "conversation_id": body["conversation_id"]},
    )
    assert follow.status_code == 200, follow.text
    assert "8am" in follow.json()["answer"]

    transcript = client.get(
        f"/api/sites/{site['id']}/conversations/{body['conversation_id']}",
        headers=headers,
    )
    assert transcript.status_code == 200
    roles = [message["role"] for message in transcript.json()["messages"]]
    assert roles == ["visitor", "assistant", "visitor", "assistant"]


def test_other_user_cannot_read_the_site(client: TestClient):
    with engine.connect() as connection:
        connection.execute(text("SELECT 1"))
    first = client.post(
        "/api/auth/login",
        json={"email": "ada@example.com", "password": "correct-horse"},
    )
    # The register test may have run first; create the account if this test is alone.
    if first.status_code != 200:
        first = client.post(
            "/api/auth/register",
            json={"name": "Ada", "email": "ada@example.com", "password": "correct-horse"},
        )
    owner = first.json()["token"]
    site = client.post("/api/sites/sample", headers={"Authorization": f"Bearer {owner}"})
    site_id = site.json()["id"]

    other = client.post(
        "/api/auth/register",
        json={"name": "Bea", "email": "bea@example.com", "password": "correct-horse"},
    )
    assert other.status_code == 201
    hidden = client.get(
        f"/api/sites/{site_id}",
        headers={"Authorization": f"Bearer {other.json()['token']}"},
    )
    assert hidden.status_code == 404
