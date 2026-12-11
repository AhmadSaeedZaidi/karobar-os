from __future__ import annotations

import json
import re
from datetime import UTC, datetime
from typing import Any

from sqlmodel import Session

from app.db.repositories import media_repo, message_repo, module_repo, record_repo
from app.models import Business, Conversation, Message

HISTORY_LIMIT = 12
SAMPLE_RECORDS_PER_MODULE = 5
MAX_SAMPLE_LENGTH = 300
CONTEXT_CLOSE_TAG = re.compile(r"</\s*business_context", re.IGNORECASE)


def neutralize_context_tags(value: str) -> str:
    return CONTEXT_CLOSE_TAG.sub(r"<\/business_context", value)


def build_business_context(session: Session, business: Business) -> str:
    lines = [
        f"Business name: {neutralize_context_tags(business.name)}",
        f"Today's date: {datetime.now(UTC).date().isoformat()}",
        "Modules:",
    ]
    for module in module_repo.list_for_business(session, business.id):
        described = ", ".join(
            f"{neutralize_context_tags(str(field.get('key')))} ({neutralize_context_tags(str(field.get('type')))})"
            for field in module.fields_json or []
            if isinstance(field, dict)
        )
        lines.append(
            f"- {neutralize_context_tags(module.key)}: {neutralize_context_tags(module.title)} "
            f"| fields: {described}"
        )
        records = record_repo.list(session, business.id, module.key, limit=SAMPLE_RECORDS_PER_MODULE)
        for record in records:
            payload = json.dumps(record.data_json or {}, ensure_ascii=False, default=str)
            if len(payload) > MAX_SAMPLE_LENGTH:
                payload = payload[:MAX_SAMPLE_LENGTH] + "..."
            lines.append(
                f"  * id={record.id} title={neutralize_context_tags(record.title)} "
                f"status={neutralize_context_tags(record.status)} data={neutralize_context_tags(payload)}"
            )
    return "\n".join(lines)


def build_history(
    session: Session,
    business: Business,
    conversation: Conversation,
    message: Message,
) -> list[dict[str, Any]]:
    rows = message_repo.list_for_conversation(session, conversation.id, HISTORY_LIMIT)
    if message.id not in {row.id for row in rows}:
        rows = rows[1:] + [message]
    turns: list[dict[str, Any]] = []
    for row in rows:
        role = "assistant" if row.direction == "outbound" else "user"
        text = row.body or ""
        if row.id == message.id:
            text = attach_media_text(session, business, row, text)
        turns.append({"role": role, "content": [{"type": "text", "text": text}]})
    return turns


def attach_media_text(
    session: Session,
    business: Business,
    message: Message,
    text: str,
) -> str:
    if not message.media_asset_id:
        return text
    asset = media_repo.get(session, business.id, message.media_asset_id)
    if asset is None:
        return text
    extracted = (asset.extracted_text or "").strip()
    structured = asset.structured_json or {}
    if not extracted and not structured:
        return text
    parts = [text] if text.strip() else []
    if extracted:
        parts.append(f"Text extracted from the attached image:\n{extracted}")
    if structured:
        parts.append(
            "Structured data read from the image:\n"
            + json.dumps(structured, ensure_ascii=False, default=str)
        )
    return "\n".join(parts)
