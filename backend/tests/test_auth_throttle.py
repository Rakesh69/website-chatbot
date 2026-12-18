from types import SimpleNamespace

import pytest

from app.api.routes import auth
from app.core.errors import RateLimited


def _request(host: str = "10.0.0.1"):
    return SimpleNamespace(client=SimpleNamespace(host=host))


@pytest.fixture(autouse=True)
def _fresh_limiter():
    auth.limiter.reset()
    yield
    auth.limiter.reset()


def test_login_attempts_are_capped_per_address_and_email():
    limit = auth.get_settings().auth_rate_limit
    for _ in range(limit):
        auth.throttle(_request(), "login", "me@example.com")
    with pytest.raises(RateLimited):
        auth.throttle(_request(), "login", "ME@example.com ")


def test_other_emails_and_addresses_are_unaffected():
    limit = auth.get_settings().auth_rate_limit
    for _ in range(limit):
        auth.throttle(_request(), "login", "me@example.com")
    auth.throttle(_request(), "login", "you@example.com")
    auth.throttle(_request("10.0.0.2"), "login", "me@example.com")
