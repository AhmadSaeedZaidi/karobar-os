from __future__ import annotations

from typing import Any

import pytest
from botocore.exceptions import ClientError
from fastapi.testclient import TestClient
from sqlmodel import Session, select

from app.core.config import MEDIA_MAX_BYTES
from app.db.repositories import business_repo, channel_repo, media_repo, user_repo
from app.models import MediaAsset, utcnow
from app.services.whatsapp.inbound import process_inbound
from app.services.whatsapp.parsers import ParsedMessage
from tests.conftest import business_id, onboard

PNG_BYTES = b"\x89PNG\r\n\x1a\n" + b"demo-image-bytes"
JPEG_BYTES = b"\xff\xd8\xff\xe0" + b"demo-jpeg-bytes"
HTML_BYTES = b"<html><script>alert(1)</script></html>"


class FailingStorage:
    def __init__(self, error: ClientError) -> None:
        self.error = error

    def get(self, key: str) -> bytes:
        raise self.error


def storage_error(code: str, http_status: int | None = None) -> ClientError:
    response: dict[str, Any] = {"Error": {"Code": code, "Message": "storage failure"}}
    if http_status is not None:
        response["ResponseMetadata"] = {"HTTPStatusCode": http_status}
    return ClientError(response, "GetObject")


def build_channel(session: Session, slug: str = "demo-media-business") -> tuple[Any, Any]:
    user = user_repo.create(
        session,
        email=f"owner-{slug}@example.com",
        password_hash="hash",
        full_name="Demo Owner",
    )
    business = business_repo.create(session, owner_id=user.id, name="Demo Kiriana", slug=slug)
    channel = channel_repo.create(
        session,
        business_id=business.id,
        phone_number="0000000000",
        phone_number_id=f"pn-{slug}",
        waba_id=None,
        access_token="",
        verify_token="verify-token",
        status="connected",
        attached_at=utcnow(),
    )
    return business, channel


def inbound_message(wa_message_id: str, phone_number_id: str) -> ParsedMessage:
    return ParsedMessage(
        kind="image",
        body="",
        wa_message_id=wa_message_id,
        wa_id="0000000000",
        display_name="Demo Customer",
        mime_type="image/jpeg",
        timestamp=utcnow(),
        phone_number_id=phone_number_id,
    )


def test_simulator_upload_accepts_a_png(client: TestClient, engine, monkeypatch) -> None:
    monkeypatch.setattr("app.services.dispatch.run_agent", lambda *args, **kwargs: None)
    onboard(client, template_key="kiriana")
    response = client.post(
        "/api/v1/simulator/media",
        files={"file": ("shelf.png", PNG_BYTES, "image/png")},
        data={"from_name": "Demo Customer", "from_phone": "0000000000"},
    )
    assert response.status_code == 200, response.text
    with Session(engine) as session:
        assets = list(session.exec(select(MediaAsset)).all())
    assert len(assets) == 1
    assert assets[0].mime_type == "image/png"
    assert assets[0].size_bytes == len(PNG_BYTES)


def test_simulator_upload_rejects_a_disallowed_content_type(client: TestClient, monkeypatch) -> None:
    monkeypatch.setattr("app.services.dispatch.run_agent", lambda *args, **kwargs: None)
    onboard(client, template_key="kiriana")
    response = client.post(
        "/api/v1/simulator/media",
        files={"file": ("note.html", HTML_BYTES, "text/html")},
        data={"from_name": "Demo Customer", "from_phone": "0000000000"},
    )
    assert response.status_code == 415, response.text


def test_simulator_upload_rejects_bytes_that_are_not_an_image(client: TestClient, monkeypatch) -> None:
    monkeypatch.setattr("app.services.dispatch.run_agent", lambda *args, **kwargs: None)
    onboard(client, template_key="kiriana")
    response = client.post(
        "/api/v1/simulator/media",
        files={"file": ("shelf.png", HTML_BYTES, "image/png")},
        data={"from_name": "Demo Customer", "from_phone": "0000000000"},
    )
    assert response.status_code == 415, response.text


def test_simulator_upload_rejects_a_file_over_the_limit(client: TestClient, monkeypatch) -> None:
    monkeypatch.setattr("app.services.dispatch.run_agent", lambda *args, **kwargs: None)
    onboard(client, template_key="kiriana")
    oversized = PNG_BYTES + b"0" * MEDIA_MAX_BYTES
    response = client.post(
        "/api/v1/simulator/media",
        files={"file": ("shelf.png", oversized, "image/png")},
        data={"from_name": "Demo Customer", "from_phone": "0000000000"},
    )
    assert response.status_code == 413, response.text


def test_media_route_serves_allowed_images_inline_with_nosniff(client: TestClient, engine, monkeypatch) -> None:
    monkeypatch.setattr("app.services.dispatch.run_agent", lambda *args, **kwargs: None)
    onboard(client, template_key="kiriana")
    response = client.post(
        "/api/v1/simulator/media",
        files={"file": ("shelf.jpg", JPEG_BYTES, "image/jpeg")},
        data={"from_name": "Demo Customer", "from_phone": "0000000000"},
    )
    assert response.status_code == 200, response.text
    with Session(engine) as session:
        assets = list(session.exec(select(MediaAsset)).all())
    assert len(assets) == 1
    media = client.get(f"/api/v1/media/{assets[0].id}")
    assert media.status_code == 200
    assert media.content == JPEG_BYTES
    assert media.headers["content-type"] == "image/jpeg"
    assert media.headers["x-content-type-options"] == "nosniff"
    assert media.headers["content-disposition"].startswith("inline")


def test_media_route_refuses_a_stored_asset_that_is_not_an_allowed_image(client: TestClient, engine) -> None:
    onboard(client, template_key="kiriana")
    with Session(engine) as session:
        asset = media_repo.create(
            session,
            business_id=business_id(client),
            mime_type="text/html",
            size_bytes=len(HTML_BYTES),
            storage_key="business-1/page.html",
        )
        asset_id = asset.id
    response = client.get(f"/api/v1/media/{asset_id}")
    assert response.status_code == 415, response.text


@pytest.mark.parametrize(
    ("code", "http_status", "expected"),
    [
        ("NoSuchKey", None, 404),
        ("Unexpected", 404, 404),
        ("AccessDenied", None, 403),
        ("Unexpected", 403, 403),
        ("SlowDown", 503, 502),
    ],
)
def test_media_route_maps_storage_failures(
    client: TestClient,
    engine,
    monkeypatch,
    code: str,
    http_status: int | None,
    expected: int,
) -> None:
    onboard(client, template_key="kiriana")
    with Session(engine) as session:
        asset = media_repo.create(
            session,
            business_id=business_id(client),
            mime_type="image/jpeg",
            size_bytes=3,
            storage_key="business-1/stored.jpg",
        )
        asset_id = asset.id
    monkeypatch.setattr(
        "app.api.routes.media.get_storage",
        lambda: FailingStorage(storage_error(code, http_status)),
    )
    response = client.get(f"/api/v1/media/{asset_id}")
    assert response.status_code == expected, response.text


def test_inbound_drops_media_with_a_disallowed_type(session: Session, monkeypatch) -> None:
    monkeypatch.setattr("app.services.dispatch.run_agent", lambda *args, **kwargs: None)
    business, channel = build_channel(session, "demo-inbound-type")
    result = process_inbound(
        session,
        channel,
        inbound_message("wamid.media.type", channel.phone_number_id),
        media_bytes=HTML_BYTES,
        media_mime="text/html",
    )
    assert result.message.media_asset_id is None
    assert result.message.body == "[image attachment]"
    assets = list(session.exec(select(MediaAsset).where(MediaAsset.business_id == business.id)).all())
    assert assets == []


def test_inbound_drops_media_over_the_limit(session: Session, monkeypatch) -> None:
    monkeypatch.setattr("app.services.dispatch.run_agent", lambda *args, **kwargs: None)
    business, channel = build_channel(session, "demo-inbound-size")
    result = process_inbound(
        session,
        channel,
        inbound_message("wamid.media.size", channel.phone_number_id),
        media_bytes=JPEG_BYTES + b"0" * MEDIA_MAX_BYTES,
        media_mime="image/jpeg",
    )
    assert result.message.media_asset_id is None
    assets = list(session.exec(select(MediaAsset).where(MediaAsset.business_id == business.id)).all())
    assert assets == []


def test_inbound_stores_allowed_media(session: Session, monkeypatch) -> None:
    monkeypatch.setattr("app.services.dispatch.run_agent", lambda *args, **kwargs: None)
    business, channel = build_channel(session, "demo-inbound-allowed")
    result = process_inbound(
        session,
        channel,
        inbound_message("wamid.media.allowed", channel.phone_number_id),
        media_bytes=JPEG_BYTES,
        media_mime="image/jpeg",
    )
    assert result.message.media_asset_id is not None
    assets = list(session.exec(select(MediaAsset).where(MediaAsset.business_id == business.id)).all())
    assert len(assets) == 1
    assert assets[0].mime_type == "image/jpeg"
    assert assets[0].size_bytes == len(JPEG_BYTES)
