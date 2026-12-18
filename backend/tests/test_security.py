from datetime import UTC, datetime, timedelta

import jwt
import pytest

from app.core.config import Settings
from app.core.errors import AuthenticationError
from app.core.security import (
    create_access_token,
    decode_access_token,
    hash_password,
    verify_password,
)

SETTINGS = Settings(_env_file=None, jwt_secret="k" * 40)


def test_password_round_trip():
    hashed = hash_password("correct horse")
    assert hashed != "correct horse"
    assert verify_password("correct horse", hashed)
    assert not verify_password("wrong horse", hashed)


def test_overlong_passwords_are_rejected_not_truncated():
    with pytest.raises(ValueError):
        hash_password("a" * 73)
    assert not verify_password("a" * 73, hash_password("a" * 72))


def test_verify_survives_a_corrupt_hash():
    assert not verify_password("anything", "not-a-bcrypt-hash")


def test_token_round_trip():
    token = create_access_token(42, SETTINGS)
    assert decode_access_token(token, SETTINGS)["sub"] == "42"


def test_expired_token_is_rejected():
    past = datetime.now(UTC) - timedelta(hours=1)
    token = jwt.encode({"sub": "1", "exp": past}, SETTINGS.jwt_secret, algorithm="HS256")
    with pytest.raises(AuthenticationError, match="expired"):
        decode_access_token(token, SETTINGS)


def test_token_signed_with_another_secret_is_rejected():
    forged = create_access_token(1, Settings(_env_file=None, jwt_secret="z" * 40))
    with pytest.raises(AuthenticationError):
        decode_access_token(forged, SETTINGS)


def test_token_without_expiry_is_rejected():
    token = jwt.encode({"sub": "1"}, SETTINGS.jwt_secret, algorithm="HS256")
    with pytest.raises(AuthenticationError):
        decode_access_token(token, SETTINGS)
