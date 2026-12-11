from __future__ import annotations

import hashlib
import hmac
import json

from fastapi.testclient import TestClient
from sqlmodel import Session, select

from app.core.config import get_settings
from app.models import Message
from tests.conftest import onboard


def build_payload(
    message_id: str = "wamid.demo.1",
    phone_number_id: str = "pn-webhook-1",
    text: str = "Assalam o alaikum",
) -> dict:
    return {
        "object": "whatsapp_business_account",
        "entry": [
            {
                "id": "entry-1",
                "changes": [
                    {
                        "field": "messages",
                        "value": {
                            "messaging_product": "whatsapp",
                            "metadata": {"display_phone_number": "0000000000", "phone_number_id": phone_number_id},
                            "contacts": [{"profile": {"name": "Test Customer"}, "wa_id": "0000000000"}],
                            "messages": [
                                {
                                    "from": "0000000000",
                                    "id": message_id,
                                    "timestamp": "1765500000",
                                    "type": "text",
                                    "text": {"body": text},
                                }
                            ],
                        },
                    }
                ],
            }
        ],
    }


def sign(body: bytes) -> str:
    secret = get_settings().whatsapp_app_secret
    return "sha256=" + hmac.new(secret.encode("utf-8"), body, hashlib.sha256).hexdigest()


def attach_channel(client: TestClient, phone_number_id: str = "pn-webhook-1") -> None:
    response = client.post(
        "/api/v1/onboarding/whatsapp",
        json={"phone_number": "0000000000", "phone_number_id": phone_number_id},
    )
    assert response.status_code == 200, response.text


def test_verification_challenge_is_returned_for_the_right_token(client: TestClient) -> None:
    response = client.get(
        "/api/v1/whatsapp/webhook",
        params={
            "hub.mode": "subscribe",
            "hub.verify_token": get_settings().whatsapp_verify_token,
            "hub.challenge": "123456",
        },
    )
    assert response.status_code == 200
    assert response.text == "123456"


def test_verification_challenge_is_rejected_for_the_wrong_token(client: TestClient) -> None:
    response = client.get(
        "/api/v1/whatsapp/webhook",
        params={"hub.mode": "subscribe", "hub.verify_token": "wrong-token", "hub.challenge": "123456"},
    )
    assert response.status_code == 403


def test_webhook_rejects_a_bad_signature(client: TestClient, monkeypatch) -> None:
    monkeypatch.setattr("app.services.dispatch.run_agent", lambda *args, **kwargs: None)
    onboard(client)
    attach_channel(client)
    body = json.dumps(build_payload()).encode("utf-8")
    response = client.post("/api/v1/whatsapp/webhook", content=body, headers={"x-hub-signature-256": "sha256=deadbeef"})
    assert response.status_code == 403


def test_webhook_stores_the_message_and_deduplicates(client: TestClient, engine, monkeypatch) -> None:
    monkeypatch.setattr("app.services.dispatch.run_agent", lambda *args, **kwargs: None)
    onboard(client)
    attach_channel(client)
    body = json.dumps(build_payload()).encode("utf-8")
    headers = {"x-hub-signature-256": sign(body), "content-type": "application/json"}

    first = client.post("/api/v1/whatsapp/webhook", content=body, headers=headers)
    assert first.status_code == 200, first.text
    assert first.json()["accepted"] == 1

    with Session(engine) as session:
        messages = list(session.exec(select(Message)).all())
    assert len(messages) == 1
    assert messages[0].body == "Assalam o alaikum"
    assert messages[0].direction == "inbound"
    assert messages[0].wa_message_id == "wamid.demo.1"

    second = client.post("/api/v1/whatsapp/webhook", content=body, headers=headers)
    assert second.status_code == 200
    assert second.json()["accepted"] == 0

    with Session(engine) as session:
        messages = list(session.exec(select(Message)).all())
    assert len(messages) == 1


def test_webhook_without_an_app_secret_accepts_unsigned_payloads(client: TestClient, engine, monkeypatch) -> None:
    monkeypatch.setattr("app.services.dispatch.run_agent", lambda *args, **kwargs: None)
    monkeypatch.setattr(get_settings(), "whatsapp_app_secret", "")
    onboard(client)
    attach_channel(client, phone_number_id="pn-webhook-2")
    body = json.dumps(build_payload(message_id="wamid.demo.2", phone_number_id="pn-webhook-2")).encode("utf-8")
    response = client.post("/api/v1/whatsapp/webhook", content=body, headers={"content-type": "application/json"})
    assert response.status_code == 200
    assert response.json()["accepted"] == 1


def test_webhook_ignores_numbers_that_are_not_attached(client: TestClient, engine, monkeypatch) -> None:
    monkeypatch.setattr("app.services.dispatch.run_agent", lambda *args, **kwargs: None)
    onboard(client)
    body = json.dumps(build_payload(phone_number_id="unknown-number-id")).encode("utf-8")
    headers = {"x-hub-signature-256": sign(body), "content-type": "application/json"}
    response = client.post("/api/v1/whatsapp/webhook", content=body, headers=headers)
    assert response.status_code == 200
    assert response.json()["accepted"] == 0
    with Session(engine) as session:
        assert list(session.exec(select(Message)).all()) == []
