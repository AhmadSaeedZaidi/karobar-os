from __future__ import annotations

from collections.abc import Iterator

import pytest
from fastapi.testclient import TestClient
from sqlmodel import Session, select

from app.core.config import reset_settings_cache
from app.models import WhatsappChannel
from tests.conftest import register

DEMO_PHONE = "+923000000000"
DEMO_PHONE_ID = "000000000000000"


@pytest.fixture()
def demo_number(monkeypatch) -> Iterator[None]:
    monkeypatch.setenv("DEMO_WHATSAPP_PHONE_NUMBER", DEMO_PHONE)
    monkeypatch.setenv("DEMO_WHATSAPP_PHONE_NUMBER_ID", DEMO_PHONE_ID)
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
