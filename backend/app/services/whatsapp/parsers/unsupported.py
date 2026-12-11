from __future__ import annotations

from typing import Any

from app.services.whatsapp.parsers.base import (
    ParsedMessage,
    contact_identity,
    message_timestamp,
    phone_number_id,
)

MEDIA_KEYS = ("image", "audio", "video", "document", "sticker")


def parse(message: dict[str, Any], context: dict[str, Any]) -> ParsedMessage:
    wa_id, display_name = contact_identity(context)
    media_id: str | None = None
    mime_type: str | None = None
    for key in MEDIA_KEYS:
        payload = message.get(key)
        if isinstance(payload, dict):
            media_id = payload.get("id")
            mime_type = payload.get("mime_type")
            break
    return ParsedMessage(
        kind="unsupported",
        body=str(message.get("type") or "unknown"),
        media_id=media_id,
        mime_type=mime_type,
        wa_message_id=message.get("id"),
        wa_id=wa_id,
        display_name=display_name,
        timestamp=message_timestamp(message),
        phone_number_id=phone_number_id(context),
        raw=message,
    )
