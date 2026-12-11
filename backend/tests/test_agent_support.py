from __future__ import annotations

from typing import Any

from sqlmodel import Session

from app.core.crypto import encrypt
from app.db.repositories import (
    business_repo,
    channel_repo,
    contact_repo,
    conversation_repo,
    media_repo,
    message_repo,
    user_repo,
)
from app.models import Business, Contact, Conversation, MediaAsset, Message, WhatsappChannel
from app.services.agent.tools import ToolContext
from app.services.templates.provisioner import provision_business

FAKE_PHONE = "0000000000"


def build_business(session: Session, name: str, slug: str, template_key: str = "kiriana") -> Business:
    owner = user_repo.create(
        session,
        email=f"{slug}@example.com",
        password_hash="hash",
        full_name="Demo Owner",
    )
    business = business_repo.create(session, owner_id=owner.id, name=name, slug=slug)
    provision_business(session, business, template_key)
    return business


def build_channel(
    session: Session,
    business: Business,
    phone_number_id: str = "pn-test-1",
    access_token: str = "test-token",
    status: str = "connected",
) -> WhatsappChannel:
    return channel_repo.create(
        session,
        business_id=business.id,
        phone_number=FAKE_PHONE,
        phone_number_id=phone_number_id,
        access_token=encrypt(access_token),
        verify_token="verify-token",
        status=status,
    )


def build_chat(
    session: Session,
    business: Business,
    body: str = "Assalam o alaikum",
    wa_id: str = FAKE_PHONE,
    display_name: str = "Demo Customer",
) -> tuple[Contact, Conversation, Message]:
    contact = contact_repo.get_or_create(session, business.id, wa_id, display_name)
    conversation = conversation_repo.get_or_create(session, business.id, contact.id)
    message = message_repo.create(
        session,
        business_id=business.id,
        conversation_id=conversation.id,
        direction="inbound",
        body=body,
        message_type="text",
    )
    return contact, conversation, message


def build_media_asset(
    session: Session,
    business: Business,
    mime_type: str = "image/jpeg",
    storage_key: str = "media/demo-invoice.jpg",
) -> MediaAsset:
    return media_repo.create(
        session,
        business_id=business.id,
        wa_media_id="wamid.media.1",
        mime_type=mime_type,
        size_bytes=16,
        storage_key=storage_key,
    )


def build_image_message(
    session: Session,
    business: Business,
    asset: MediaAsset,
    body: str = "yeh list hai",
) -> tuple[Contact, Conversation, Message]:
    contact = contact_repo.get_or_create(session, business.id, FAKE_PHONE, "Demo Customer")
    conversation = conversation_repo.get_or_create(session, business.id, contact.id)
    message = message_repo.create(
        session,
        business_id=business.id,
        conversation_id=conversation.id,
        direction="inbound",
        body=body,
        message_type="image",
        media_asset_id=asset.id,
    )
    return contact, conversation, message


def tool_context(
    session: Session,
    business: Business,
    contact: Contact,
    conversation: Conversation,
    message: Message,
) -> ToolContext:
    return ToolContext(
        session=session,
        business=business,
        channel=None,
        conversation=conversation,
        contact=contact,
        message=message,
    )


class FakeWhatsAppClient:
    sent: list[tuple[str, str]] = []

    def __init__(
        self,
        phone_number_id: str,
        access_token: str,
        api_version: str | None = None,
        transport: Any = None,
    ) -> None:
        self.phone_number_id = phone_number_id
        self.access_token = access_token

    def send_text(self, to: str, text: str) -> dict[str, Any]:
        FakeWhatsAppClient.sent.append((to, text))
        return {"messages": [{"id": "wamid.fake"}]}

    @classmethod
    def reset(cls) -> None:
        cls.sent = []
