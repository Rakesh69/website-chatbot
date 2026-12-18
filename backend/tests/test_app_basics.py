from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


def test_health_is_up_and_carries_security_headers():
    response = client.get("/api/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}
    assert response.headers["x-content-type-options"] == "nosniff"
    assert response.headers["referrer-policy"] == "no-referrer"
    assert response.headers["cache-control"] == "no-store"


def test_protected_routes_ask_for_a_bearer_token():
    response = client.get("/api/sites")
    assert response.status_code == 401
    assert response.headers["www-authenticate"] == "Bearer"


def test_bad_token_is_rejected():
    response = client.get("/api/auth/me", headers={"Authorization": "Bearer nope"})
    assert response.status_code == 401


def test_validation_errors_are_flattened_to_one_message():
    response = client.post("/api/auth/login", json={"email": "not-an-email"})
    assert response.status_code == 422
    detail = response.json()["detail"]
    assert isinstance(detail, str)
    assert "password" in detail
