from __future__ import annotations

from fastapi.testclient import TestClient
from sqlmodel import Session, select

from app.core.crypto import decrypt
from app.models import WhatsappChannel
from tests.conftest import PASSWORD, register


def test_signup_creates_user_business_and_session(client: TestClient) -> None:
    response = client.post(
        "/api/v1/auth/signup",
        json={
            "email": "Owner@Example.com",
            "password": PASSWORD,
            "full_name": "Demo Owner",
            "business_name": "Demo Kiriana",
        },
    )
    assert response.status_code == 201, response.text
    body = response.json()
    assert body["user"]["email"] == "owner@example.com"
    assert body["user"]["full_name"] == "Demo Owner"
    assert body["business"]["name"] == "Demo Kiriana"
    assert body["business"]["status"] == "onboarding"
    assert "karobar_session" in response.cookies


def test_signup_rejects_duplicate_email(client: TestClient) -> None:
    register(client)
    response = client.post(
        "/api/v1/auth/signup",
        json={
            "email": "owner@example.com",
            "password": PASSWORD,
            "full_name": "Second Owner",
            "business_name": "Second Business",
        },
    )
    assert response.status_code == 409


def test_signup_validates_password_length(client: TestClient) -> None:
    response = client.post(
        "/api/v1/auth/signup",
        json={
            "email": "owner@example.com",
            "password": "short",
            "full_name": "Demo Owner",
            "business_name": "Demo Kiriana",
        },
    )
    assert response.status_code == 422


def test_login_returns_user_and_business(client: TestClient) -> None:
    register(client)
    client.post("/api/v1/auth/logout")
    response = client.post("/api/v1/auth/login", json={"email": "owner@example.com", "password": PASSWORD})
    assert response.status_code == 200, response.text
    assert response.json()["business"]["name"] == "Demo Kiriana"
    assert "karobar_session" in response.cookies


def test_login_rejects_wrong_password(client: TestClient) -> None:
    register(client)
    response = client.post("/api/v1/auth/login", json={"email": "owner@example.com", "password": "not-the-password"})
    assert response.status_code == 401


def test_logout_clears_the_session(client: TestClient) -> None:
    register(client)
    assert client.get("/api/v1/auth/me").status_code == 200
    logout = client.post("/api/v1/auth/logout")
    assert logout.status_code == 204
    assert client.get("/api/v1/auth/me").status_code == 401


def test_me_requires_authentication(client: TestClient) -> None:
    assert client.get("/api/v1/auth/me").status_code == 401


def test_me_returns_the_channel_once_attached(client: TestClient) -> None:
    register(client)
    response = client.post(
        "/api/v1/onboarding/whatsapp",
        json={
            "phone_number": "0000000000",
            "phone_number_id": "phone-number-id-me",
            "access_token": "not-a-real-token",
            "waba_id": "waba-demo",
        },
    )
    assert response.status_code == 200, response.text
    assert response.json()["channel"]["phone_number_id"] == "phone-number-id-me"
    me = client.get("/api/v1/auth/me").json()
    assert me["channel"]["phone_number_id"] == "phone-number-id-me"
    assert "access_token" not in me["channel"]


def test_channel_access_token_is_encrypted_at_rest(client: TestClient, engine) -> None:
    register(client)
    client.post(
        "/api/v1/onboarding/whatsapp",
        json={
            "phone_number": "0000000000",
            "phone_number_id": "phone-number-id-secret",
            "access_token": "plain-token-that-must-not-be-stored",
        },
    )
    with Session(engine) as session:
        channel = session.exec(select(WhatsappChannel)).first()
    assert channel is not None
    assert channel.access_token != "plain-token-that-must-not-be-stored"
    assert "plain-token" not in (channel.access_token or "")
    assert decrypt(channel.access_token) == "plain-token-that-must-not-be-stored"
