from __future__ import annotations

from collections.abc import Iterator

import pytest
from fastapi.testclient import TestClient
from sqlmodel import Session, select

from app.core.config import reset_settings_cache
from app.core.crypto import decrypt
from app.models import WhatsappChannel
from tests.conftest import register

DEMO_PHONE = "+923000000000"
DEMO_PHONE_ID = "000000000000000"
LIVE_PHONE = "+923001234567"
LIVE_PHONE_ID = "222222222222222"
LIVE_WABA_ID = "333333333333333"
LIVE_TOKEN = "live-token-value"


@pytest.fixture()
def demo_number(monkeypatch) -> Iterator[None]:
    monkeypatch.setenv("DEMO_WHATSAPP_PHONE_NUMBER", DEMO_PHONE)
    monkeypatch.setenv("DEMO_WHATSAPP_PHONE_NUMBER_ID", DEMO_PHONE_ID)
    reset_settings_cache()
    yield
    reset_settings_cache()


@pytest.fixture()
def live_number(monkeypatch) -> Iterator[None]:
    monkeypatch.setenv("LIVE_WHATSAPP_PHONE_NUMBER", LIVE_PHONE)
    monkeypatch.setenv("LIVE_WHATSAPP_PHONE_NUMBER_ID", LIVE_PHONE_ID)
    monkeypatch.setenv("LIVE_WHATSAPP_ACCESS_TOKEN", LIVE_TOKEN)
    monkeypatch.setenv("LIVE_WHATSAPP_WABA_ID", LIVE_WABA_ID)
    monkeypatch.setenv("LIVE_WHATSAPP_ATTACH_OPEN", "true")
    reset_settings_cache()
    yield
    reset_settings_cache()


def attach(client: TestClient, phone_number: str, phone_number_id: str):
    return client.post(
        "/api/v1/onboarding/whatsapp",
        json={"phone_number": phone_number, "phone_number_id": phone_number_id},
    )


def test_options_offer_the_demo_sandbox_number(client: TestClient, demo_number: None) -> None:
    register(client)
    response = client.get("/api/v1/onboarding/whatsapp/options")

    assert response.status_code == 200
    body = response.json()
    assert body["mode"] == "demo"
    assert body["options"][0]["phone_number"] == DEMO_PHONE
    assert body["options"][0]["phone_number_id"] == DEMO_PHONE_ID


def test_two_businesses_can_attach_the_demo_sandbox_number(
    client: TestClient, session: Session, demo_number: None
) -> None:
    register(client, email="first@example.com", business_name="First Shop")
    first = attach(client, DEMO_PHONE, DEMO_PHONE_ID)
    assert first.status_code == 200, first.text
    assert first.json()["channel"]["status"] == "demo"

    client.post("/api/v1/auth/logout")
    register(client, email="second@example.com", business_name="Second Shop")
    second = attach(client, DEMO_PHONE, DEMO_PHONE_ID)
    assert second.status_code == 200, second.text
    assert second.json()["channel"]["status"] == "demo"

    channels = list(session.exec(select(WhatsappChannel)).all())
    assert len(channels) == 2
    assert {channel.status for channel in channels} == {"demo"}
    assert len({channel.phone_number_id for channel in channels}) == 2
    assert {channel.phone_number for channel in channels} == {DEMO_PHONE}


def test_a_real_number_stays_unique_across_businesses(client: TestClient, demo_number: None) -> None:
    register(client, email="first@example.com", business_name="First Shop")
    first = attach(client, "+923001111111", "111111111111111")
    assert first.status_code == 200, first.text
    assert first.json()["channel"]["status"] == "connected"
    assert first.json()["channel"]["phone_number_id"] == "111111111111111"

    client.post("/api/v1/auth/logout")
    register(client, email="second@example.com", business_name="Second Shop")
    second = attach(client, "+923001111111", "111111111111111")
    assert second.status_code == 409


def test_the_live_number_attaches_with_the_configured_token(
    client: TestClient, session: Session, live_number: None
) -> None:
    register(client)
    options = client.get("/api/v1/onboarding/whatsapp/options").json()
    assert options["mode"] == "live"
    assert [option["phone_number_id"] for option in options["options"]] == [LIVE_PHONE_ID]

    response = attach(client, LIVE_PHONE, LIVE_PHONE_ID)
    assert response.status_code == 200, response.text
    assert response.json()["channel"]["status"] == "connected"

    channel = session.exec(select(WhatsappChannel)).one()
    assert channel.phone_number_id == LIVE_PHONE_ID
    assert channel.phone_number == LIVE_PHONE
    assert channel.waba_id == LIVE_WABA_ID
    assert decrypt(channel.access_token) == LIVE_TOKEN


def test_a_second_business_cannot_take_the_live_number(client: TestClient, live_number: None) -> None:
    register(client, email="first@example.com", business_name="First Shop")
    assert attach(client, LIVE_PHONE, LIVE_PHONE_ID).status_code == 200

    client.post("/api/v1/auth/logout")
    register(client, email="second@example.com", business_name="Second Shop")
    assert attach(client, LIVE_PHONE, LIVE_PHONE_ID).status_code == 409


def test_the_live_number_is_hidden_when_attach_is_closed(
    client: TestClient, monkeypatch, live_number: None
) -> None:
    monkeypatch.setenv("LIVE_WHATSAPP_ATTACH_OPEN", "false")
    reset_settings_cache()
    register(client)

    options = client.get("/api/v1/onboarding/whatsapp/options").json()
    assert options["options"] == []
    assert options["mode"] == "manual"
    assert attach(client, LIVE_PHONE, LIVE_PHONE_ID).status_code == 409
