from __future__ import annotations

import json
from typing import Any

import pytest

from app.db.repositories import (
    business_repo,
    contact_repo,
    conversation_repo,
    event_repo,
    media_repo,
    message_repo,
    user_repo,
)
from app.services.ocr import extractor
from app.services.ocr.pipeline import process_media_asset
from app.services.storage import get_storage


class FakeResponse:
    def __init__(self, text: str) -> None:
        self.content = [{"type": "text", "text": text}]


class FakeProvider:
    def __init__(self, text: str) -> None:
        self.text = text

    def complete_vision(
        self,
        system: str,
        image_bytes: bytes,
        mime_type: str,
        instruction: str,
        max_tokens: int,
    ) -> FakeResponse:
        return FakeResponse(self.text)


def build_media(session: Any, business_id: int) -> Any:
    content = b"fake-invoice-image"
    key = f"business-{business_id}/demo-invoice.jpg"
    get_storage().put(key, content, "image/jpeg")
    return media_repo.create(
        session,
        business_id=business_id,
        mime_type="image/jpeg",
        size_bytes=len(content),
        storage_key=key,
    )


def test_pipeline_stores_extraction_and_emits_an_event(
    session: Any,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    user = user_repo.create(session, email="shop@example.com", password_hash="hash", full_name="Shop Owner")
    business = business_repo.create(session, owner_id=user.id, name="Demo Kiriana", slug="demo-kiriana-ocr")
    contact = contact_repo.get_or_create(session, business.id, "0000000000", "Demo Supplier")
    conversation = conversation_repo.get_or_create(session, business.id, contact.id)
    asset = build_media(session, business.id)
    message = message_repo.create(
        session,
        business_id=business.id,
        conversation_id=conversation.id,
        wa_message_id="wamid.demo.ocr",
        direction="inbound",
        body="[image attachment]",
        message_type="image",
        media_asset_id=asset.id,
    )
    payload = {
        "lines": [{"item": "Basmati Rice 5kg", "qty": 12, "unit": "bag", "rate": 1850}],
        "raw_text": "Supplier invoice (demo)",
    }
    monkeypatch.setattr(extractor, "get_provider", lambda: FakeProvider(json.dumps(payload)))

    lines = process_media_asset(session, business, asset, conversation, contact, message)

    assert lines == [{"item": "Basmati Rice 5kg", "qty": 12.0, "unit": "bag", "rate": 1850.0}]
    assert asset.extracted_text == "Supplier invoice (demo)"
    assert asset.structured_json["confidence"] == "high"
    assert asset.structured_json["lines"] == lines
    events = event_repo.list_since(session, business.id, 0, 50)
    extracted = [event for event in events if event.kind == "ocr.extracted"]
    assert len(extracted) == 1
    assert extracted[0].payload_json["line_count"] == 1
    assert extracted[0].payload_json["media_asset_id"] == asset.id


def test_pipeline_refuses_a_media_asset_from_another_business(
    session: Any,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    owner = user_repo.create(session, email="owner-a@example.com", password_hash="hash", full_name="Owner A")
    business_a = business_repo.create(session, owner_id=owner.id, name="Business A", slug="business-a-ocr")
    other_owner = user_repo.create(session, email="owner-b@example.com", password_hash="hash", full_name="Owner B")
    business_b = business_repo.create(session, owner_id=other_owner.id, name="Business B", slug="business-b-ocr")
    asset = build_media(session, business_b.id)
    calls: list[str] = []
    monkeypatch.setattr(extractor, "get_provider", lambda: calls.append("called"))

    with pytest.raises(ValueError):
        process_media_asset(session, business_a, asset, None, None, None)

    assert calls == []
    assert asset.extracted_text == ""


def test_pipeline_reports_a_failed_extraction(
    session: Any,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    user = user_repo.create(session, email="shop2@example.com", password_hash="hash", full_name="Shop Owner")
    business = business_repo.create(session, owner_id=user.id, name="Demo Kiriana Two", slug="demo-kiriana-ocr-two")
    contact = contact_repo.get_or_create(session, business.id, "0000000001", "Demo Supplier")
    conversation = conversation_repo.get_or_create(session, business.id, contact.id)
    asset = build_media(session, business.id)
    monkeypatch.setattr(extractor, "get_provider", lambda: FakeProvider("no idea what this says"))

    lines = process_media_asset(session, business, asset, conversation, contact, None)

    assert lines == []
    assert asset.structured_json["confidence"] == "low"
    assert asset.structured_json["error"]
    events = event_repo.list_since(session, business.id, 0, 50)
    extracted = [event for event in events if event.kind == "ocr.extracted"]
    assert extracted[0].payload_json["line_count"] == 0
