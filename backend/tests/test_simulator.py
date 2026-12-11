from __future__ import annotations

from fastapi.testclient import TestClient
from sqlmodel import Session, select

from app.core.config import get_settings
from app.models import MediaAsset, Message
from tests.conftest import onboard

IMAGE_BYTES = b"\x89PNG\r\n\x1a\n" + b"demo-image-bytes"


def test_simulator_message_creates_a_conversation_and_events(client: TestClient, engine, monkeypatch) -> None:
    monkeypatch.setattr("app.services.dispatch.run_agent", lambda *args, **kwargs: None)
    onboard(client, template_key="kiriana")
    response = client.post(
        "/api/v1/simulator/message",
        json={"from_name": "Demo Customer", "from_phone": "0000000000", "text": "Do you have rice in stock?"},
    )
    assert response.status_code == 200, response.text
    body = response.json()
    assert body["message"]["direction"] == "inbound"
    assert body["message"]["body"] == "Do you have rice in stock?"
    assert body["events"]
    assert body["events"][0]["kind"] == "message.inbound"

    with Session(engine) as session:
        messages = list(session.exec(select(Message)).all())
    assert len(messages) == 1

    state = client.get("/api/v1/dashboard/state").json()
    assert state["conversations"][0]["contact_name"] == "Demo Customer"
    assert state["cursor"] > 0


def test_simulator_media_upload_stores_the_file(client: TestClient, engine, monkeypatch) -> None:
    monkeypatch.setattr("app.services.dispatch.run_agent", lambda *args, **kwargs: None)
    onboard(client, template_key="kiriana")
    response = client.post(
        "/api/v1/simulator/media",
        files={"file": ("shelf.png", IMAGE_BYTES, "image/png")},
        data={"from_name": "Demo Customer", "from_phone": "0000000000", "caption": "This is my shelf"},
    )
    assert response.status_code == 200, response.text
    assert response.json()["message"]["message_type"] == "image"

    with Session(engine) as session:
        assets = list(session.exec(select(MediaAsset)).all())
    assert len(assets) == 1
    assert assets[0].size_bytes == len(IMAGE_BYTES)

    media = client.get(f"/api/v1/media/{assets[0].id}")
    assert media.status_code == 200
    assert media.content == IMAGE_BYTES


def test_conversation_messages_carry_the_photo_and_its_extracted_text(client: TestClient, engine, monkeypatch) -> None:
    monkeypatch.setattr("app.services.dispatch.run_agent", lambda *args, **kwargs: None)
    onboard(client, template_key="kiriana")
    response = client.post(
        "/api/v1/simulator/media",
        files={"file": ("shelf.png", IMAGE_BYTES, "image/png")},
        data={"from_name": "Demo Customer", "from_phone": "0000000000", "caption": "This is my shelf"},
    )
    assert response.status_code == 200, response.text
    conversation_id = client.get("/api/v1/dashboard/state").json()["conversations"][0]["id"]

    with Session(engine) as session:
        asset = session.exec(select(MediaAsset)).one()
        asset.extracted_text = "Basmati Rice 5kg 12 bag"
        session.add(asset)
        session.commit()
        media_id = asset.id

    messages = client.get(f"/api/v1/conversations/{conversation_id}/messages").json()["messages"]
    with_photo = [message for message in messages if message["media_asset_id"] == media_id]
    assert len(with_photo) == 1
    assert with_photo[0]["media"]["mime_type"] == "image/png"
    assert with_photo[0]["media"]["extracted_text"] == "Basmati Rice 5kg 12 bag"


def test_simulator_is_disabled_when_the_flag_is_off(client: TestClient, monkeypatch) -> None:
    monkeypatch.setattr(get_settings(), "demo_simulator_enabled", False)
    onboard(client, template_key="kiriana")
    response = client.post(
        "/api/v1/simulator/message",
        json={"from_name": "Demo Customer", "from_phone": "0000000000", "text": "hello"},
    )
    assert response.status_code == 403
