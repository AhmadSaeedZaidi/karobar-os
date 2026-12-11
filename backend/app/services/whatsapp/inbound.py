from __future__ import annotations

import logging
import uuid
from dataclasses import dataclass, field

from sqlmodel import Session

from app.core.config import ALLOWED_MEDIA_MIME_TYPES, MEDIA_MAX_BYTES, normalize_media_mime
from app.core.crypto import decrypt
from app.db.repositories import (
    business_repo,
    contact_repo,
    conversation_repo,
    media_repo,
    message_repo,
)
from app.models import Business, Contact, Conversation, Event, MediaAsset, Message, WhatsappChannel
from app.services import dispatch
from app.services.events import emit
from app.services.storage import get_storage
from app.services.whatsapp.client import WhatsAppClient
from app.services.whatsapp.parsers import ParsedMessage

logger = logging.getLogger(__name__)

EXTENSIONS = {
    "image/jpeg": ".jpg",
    "image/png": ".png",
    "image/webp": ".webp",
    "image/gif": ".gif",
    "application/pdf": ".pdf",
}


@dataclass
class InboundResult:
    message: Message
    contact: Contact
    conversation: Conversation
    events: list[Event] = field(default_factory=list)


def extension_for(mime_type: str) -> str:
    return EXTENSIONS.get(mime_type.lower().split(";")[0].strip(), ".bin")


def store_media(
    session: Session,
    channel: WhatsappChannel,
    parsed: ParsedMessage,
    content: bytes,
    mime_type: str,
) -> MediaAsset:
    key = f"business-{channel.business_id}/{uuid.uuid4().hex}{extension_for(mime_type)}"
    get_storage().put(key, content, mime_type)
    return media_repo.create(
        session,
        business_id=channel.business_id,
        wa_media_id=parsed.media_id,
        mime_type=mime_type,
        size_bytes=len(content),
        storage_key=key,
    )


def download_media(channel: WhatsappChannel, parsed: ParsedMessage) -> tuple[bytes, str] | None:
    if not parsed.media_id:
        return None
    try:
        token = decrypt(channel.access_token)
        client = WhatsAppClient(channel.phone_number_id, token)
        media = client.download_media(parsed.media_id)
        return media.content, media.mime_type
    except Exception:
        logger.exception("media download failed for message %s", parsed.wa_message_id)
        return None


def process_inbound(
    session: Session,
    channel: WhatsappChannel,
    parsed: ParsedMessage,
    media_bytes: bytes | None = None,
    media_mime: str | None = None,
) -> InboundResult:
    business = business_repo.get(session, channel.business_id)
    if business is None:
        raise ValueError("whatsapp channel has no business")
    contact = contact_repo.get_or_create(
        session,
        business.id,
        parsed.wa_id or "unknown",
        parsed.display_name or "",
    )
    conversation = conversation_repo.get_or_create(session, business.id, contact.id)
    content = media_bytes
    mime_type = media_mime
    if content is None:
        downloaded = download_media(channel, parsed)
        if downloaded is not None:
            content, mime_type = downloaded
    media_asset_id: int | None = None
    body = parsed.body
    if content is not None:
        resolved_mime = normalize_media_mime(mime_type or parsed.mime_type)
        if resolved_mime not in ALLOWED_MEDIA_MIME_TYPES:
            logger.warning(
                "inbound media %s was dropped: unsupported type %s",
                parsed.wa_message_id,
                resolved_mime,
            )
            content = None
        elif len(content) > MEDIA_MAX_BYTES:
            logger.warning(
                "inbound media %s was dropped: %d bytes exceed the %d byte limit",
                parsed.wa_message_id,
                len(content),
                MEDIA_MAX_BYTES,
            )
            content = None
        else:
            asset = store_media(session, channel, parsed, content, resolved_mime)
            media_asset_id = asset.id
        if not body:
            body = f"[{parsed.kind} attachment]"
    message = message_repo.create(
        session,
        business_id=business.id,
        conversation_id=conversation.id,
        wa_message_id=parsed.wa_message_id,
        direction="inbound",
        body=body,
        message_type=parsed.kind,
        media_asset_id=media_asset_id,
    )
    conversation_repo.touch(session, conversation)
    event = emit(
        session,
        business.id,
        "message.inbound",
        "customer",
        f"Message from {contact.display_name or contact.wa_id}",
        body[:500],
        {
            "message_id": message.id,
            "conversation_id": conversation.id,
            "media_asset_id": media_asset_id,
            "message_type": parsed.kind,
        },
    )
    dispatch.run_agent(session, business, channel, conversation, contact, message)
    return InboundResult(message=message, contact=contact, conversation=conversation, events=[event])


def business_for_channel(session: Session, channel: WhatsappChannel) -> Business | None:
    return business_repo.get(session, channel.business_id)
