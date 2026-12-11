from __future__ import annotations

from typing import Any

from app.services.whatsapp.parsers import image, interactive, text, unsupported
from app.services.whatsapp.parsers.base import ParsedMessage

HANDLERS = {
    "text": text.parse,
    "image": image.parse,
    "interactive": interactive.parse,
}


def parse_message(message: dict[str, Any], context: dict[str, Any] | None = None) -> ParsedMessage:
    handler = HANDLERS.get(str(message.get("type") or ""))
    if handler is None:
        return unsupported.parse(message, context or {})
    return handler(message, context or {})


def parse_payload(payload: dict[str, Any]) -> list[ParsedMessage]:
    parsed: list[ParsedMessage] = []
    for entry in payload.get("entry") or []:
        for change in entry.get("changes") or []:
            value = change.get("value") or {}
            context = {
                "contacts": value.get("contacts") or [],
                "metadata": value.get("metadata") or {},
            }
            for message in value.get("messages") or []:
                parsed.append(parse_message(message, context))
    return parsed
