from __future__ import annotations

from typing import Any

from app.services.whatsapp.parsers.base import (
    ParsedMessage,
    contact_identity,
    message_timestamp,
    phone_number_id,
)


def parse(message: dict[str, Any], context: dict[str, Any]) -> ParsedMessage:
    image = message.get("image") or {}
    wa_id, display_name = contact_identity(context)
    caption = image.get("caption")
    return ParsedMessage(
        kind="image",
        body=str(caption or ""),
        caption=str(caption) if caption else None,
        media_id=image.get("id"),
        mime_type=image.get("mime_type"),
        wa_message_id=message.get("id"),
        wa_id=wa_id,
        display_name=display_name,
        timestamp=message_timestamp(message),
        phone_number_id=phone_number_id(context),
        raw=message,
    )
