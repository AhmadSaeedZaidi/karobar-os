from __future__ import annotations

import logging
from typing import Any

from sqlmodel import Session

from app.models import Business, Contact, Conversation, MediaAsset, Message
from app.services.events import emit
from app.services.ocr.extractor import extract_invoice_lines
from app.services.storage import get_storage

logger = logging.getLogger(__name__)

EVENT_KIND = "ocr.extracted"


def load_media_bytes(media_asset: MediaAsset) -> bytes:
    return get_storage().get(media_asset.storage_key)


def store_extraction(session: Session, media_asset: MediaAsset, result: dict[str, Any]) -> dict[str, Any]:
    lines = result.get("lines")
    structured: dict[str, Any] = {
        "lines": lines if isinstance(lines, list) else [],
        "confidence": str(result.get("confidence", "low")),
    }
    error = result.get("error")
    if error:
        structured["error"] = str(error)
    media_asset.extracted_text = str(result.get("raw_text", ""))[:8000]
    media_asset.structured_json = structured
    session.add(media_asset)
    session.commit()
    session.refresh(media_asset)
    return structured


def process_media_asset(
    session: Session,
    business: Business,
    media_asset: MediaAsset,
    conversation: Conversation | None,
    contact: Contact | None,
    message: Message | None,
    image_bytes: bytes | None = None,
) -> list[dict[str, Any]]:
    if media_asset.business_id != business.id:
        raise ValueError("the media asset belongs to a different business")
    content = image_bytes
    if content is None:
        try:
            content = load_media_bytes(media_asset)
        except Exception:
            logger.exception("media bytes could not be loaded for media asset %s", media_asset.id)
            content = None
    if content is None:
        result: dict[str, Any] = {
            "lines": [],
            "raw_text": "",
            "confidence": "low",
            "error": "the media bytes could not be loaded",
        }
    else:
        result = extract_invoice_lines(content, media_asset.mime_type)
    structured = store_extraction(session, media_asset, result)
    lines = structured.get("lines") or []
    detail = f"{structured.get('confidence', 'low')} confidence"
    error = structured.get("error")
    if error:
        detail = f"{detail}. {error}"
    emit(
        session,
        business.id,
        EVENT_KIND,
        "agent",
        f"Read {len(lines)} line item(s) from the photo",
        detail,
        {
            "media_asset_id": media_asset.id,
            "line_count": len(lines),
            "confidence": structured.get("confidence", "low"),
            "message_id": message.id if message is not None else None,
            "conversation_id": conversation.id if conversation is not None else None,
            "contact_id": contact.id if contact is not None else None,
        },
    )
    return list(lines)
