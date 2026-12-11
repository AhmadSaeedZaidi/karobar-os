from __future__ import annotations

from typing import Any

from app.services.whatsapp.parsers.base import (
    ParsedMessage,
    contact_identity,
    message_timestamp,
    phone_number_id,
)


def parse(message: dict[str, Any], context: dict[str, Any]) -> ParsedMessage:
    interactive = message.get("interactive") or {}
    reply_type = interactive.get("type")
    wa_id, display_name = contact_identity(context)
    button_payload: str | None = None
    list_reply_id: str | None = None
    list_reply_title: str | None = None
    body = ""
    if reply_type == "button_reply":
        button = interactive.get("button_reply") or {}
        button_payload = button.get("payload")
        list_reply_title = button.get("title")
        body = str(button.get("title") or "")
    elif reply_type == "list_reply":
        reply = interactive.get("list_reply") or {}
        list_reply_id = reply.get("id")
        list_reply_title = reply.get("title")
        body = str(reply.get("title") or "")
    else:
        body = str(interactive.get("body", {}).get("text") or "")
    return ParsedMessage(
        kind="interactive",
        body=body,
        button_payload=button_payload,
        list_reply_id=list_reply_id,
        list_reply_title=list_reply_title,
        wa_message_id=message.get("id"),
        wa_id=wa_id,
        display_name=display_name,
        timestamp=message_timestamp(message),
        phone_number_id=phone_number_id(context),
        raw=message,
    )
