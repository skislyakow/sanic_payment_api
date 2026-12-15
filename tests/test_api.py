from sanic_testing.testing import SanicTestClient

from src.main import app

client = SanicTestClient(app)


def test_health_check():
    _, response = client.get("/")
    assert response.status == 200
    assert response.json == {"status": "ok"}


def test_protected_route_requires_token():
    _, response = client.get("/users/me")
    assert response.status == 401


def test_login_rejects_empty_payload():
    _, response = client.post("/users/login", json={})
    assert response.status == 400


def test_webhook_rejects_empty_payload():
    _, response = client.post("/webhooks/payment", json={})
    assert response.status == 400
