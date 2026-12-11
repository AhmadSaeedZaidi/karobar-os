from __future__ import annotations

import hashlib
import hmac
import logging
from typing import Any

from fastapi import BackgroundTasks, HTTPException
from sqlmodel import Session

from app.core.config import get_settings
from app.db.repositories import channel_repo, message_repo
from app.db.session import get_engine
from app.models import WhatsappChannel
from app.services.whatsapp.inbound import process_inbound
from app.services.whatsapp.parsers import ParsedMessage, parse_payload

logger = logging.getLogger(__name__)


def verify_challenge(mode: str | None, verify_token: str | None, challenge: str | None) -> str:
    expected = get_settings().whatsapp_verify_token
    if mode == "subscribe" and verify_token is not None and hmac.compare_digest(verify_token, expected):
        return challenge or ""
    raise HTTPException(status_code=403, detail="Webhook verification failed")


def is_valid_signature(body: bytes, signature: str | None) -> bool:
    secret = get_settings().whatsapp_app_secret
    if not secret:
        return True
    if not signature:
        return False
    expected = "sha256=" + hmac.new(secret.encode("utf-8"), body, hashlib.sha256).hexdigest()
    return hmac.compare_digest(expected, signature)


def is_duplicate(session: Session, parsed: ParsedMessage) -> bool:
    if not parsed.wa_message_id:
        return False
    return message_repo.get_by_wa_message_id(session, parsed.wa_message_id) is not None


def resolve_channel(session: Session, parsed: ParsedMessage) -> WhatsappChannel | None:
    if not parsed.phone_number_id:
        return None
    return channel_repo.get_by_phone_number_id(session, parsed.phone_number_id)


def schedule_inbound(background_tasks: BackgroundTasks, session: Session, payload: dict[str, Any]) -> int:
    accepted = 0
    for parsed in parse_payload(payload):
        if is_duplicate(session, parsed):
            continue
        channel = resolve_channel(session, parsed)
        if channel is None:
            logger.warning("no channel bound to phone number id %s", parsed.phone_number_id)
            continue
        background_tasks.add_task(process_channel_message, channel.id, parsed)
        accepted += 1
    return accepted


def process_channel_message(channel_id: int, parsed: ParsedMessage) -> None:
    with Session(get_engine()) as session:
        channel = session.get(WhatsappChannel, channel_id)
        if channel is None:
            return
        if is_duplicate(session, parsed):
            return
        try:
            process_inbound(session, channel, parsed)
        except Exception:
            logger.exception("inbound message processing failed")
