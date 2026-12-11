from __future__ import annotations

from typing import Any

from app.services.whatsapp.parsers.base import (
    ParsedMessage,
    contact_identity,
    message_timestamp,
    phone_number_id,
)


def parse(message: dict[str, Any], context: dict[str, Any]) -> ParsedMessage:
    text = message.get("text") or {}
    wa_id, display_name = contact_identity(context)
    return ParsedMessage(
        kind="text",
        body=str(text.get("body") or ""),
        wa_message_id=message.get("id"),
        wa_id=wa_id,
        display_name=display_name,
        timestamp=message_timestamp(message),
        phone_number_id=phone_number_id(context),
        raw=message,
    )
