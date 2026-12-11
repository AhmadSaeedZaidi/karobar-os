from __future__ import annotations

from dataclasses import dataclass, field
from datetime import UTC, datetime
from typing import Any


@dataclass
class ParsedMessage:
    kind: str
    body: str = ""
    wa_message_id: str | None = None
    wa_id: str | None = None
    display_name: str | None = None
    media_id: str | None = None
    mime_type: str | None = None
    caption: str | None = None
    button_payload: str | None = None
    list_reply_id: str | None = None
    list_reply_title: str | None = None
    timestamp: datetime | None = None
    phone_number_id: str | None = None
    raw: dict[str, Any] = field(default_factory=dict)


def contact_identity(context: dict[str, Any]) -> tuple[str | None, str | None]:
    contacts = context.get("contacts") or []
    if not contacts:
        return None, None
    first = contacts[0] or {}
    profile = first.get("profile") or {}
    return first.get("wa_id"), profile.get("name")


def phone_number_id(context: dict[str, Any]) -> str | None:
    metadata = context.get("metadata") or {}
    return metadata.get("phone_number_id")


def message_timestamp(message: dict[str, Any]) -> datetime | None:
    raw = message.get("timestamp")
    if raw is None:
        return None
    try:
        return datetime.fromtimestamp(int(raw), tz=UTC)
    except (TypeError, ValueError):
        return None
