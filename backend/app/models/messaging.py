from __future__ import annotations

from datetime import datetime

from sqlalchemy import JSON, Column, UniqueConstraint
from sqlmodel import Field

from app.models.base import TimestampMixin


class Contact(TimestampMixin, table=True):
    __tablename__ = "contact"
    __table_args__ = (UniqueConstraint("business_id", "wa_id", name="uq_contact_business_wa"),)

    id: int | None = Field(default=None, primary_key=True)
    business_id: int = Field(foreign_key="business.id", index=True)
    wa_id: str = Field(max_length=64)
    display_name: str = Field(default="", max_length=200)


class Conversation(TimestampMixin, table=True):
    __tablename__ = "conversation"

    id: int | None = Field(default=None, primary_key=True)
    business_id: int = Field(foreign_key="business.id", index=True)
    contact_id: int = Field(foreign_key="contact.id", index=True)
    status: str = Field(default="open", max_length=32)
    last_message_at: datetime | None = Field(default=None)


class Message(TimestampMixin, table=True):
    __tablename__ = "message"

    id: int | None = Field(default=None, primary_key=True)
    business_id: int = Field(foreign_key="business.id", index=True)
    conversation_id: int = Field(foreign_key="conversation.id", index=True)
    wa_message_id: str | None = Field(default=None, unique=True, max_length=128)
    direction: str = Field(max_length=16)
    body: str = Field(default="", max_length=8000)
    message_type: str = Field(default="text", max_length=32)
    media_asset_id: int | None = Field(default=None)


class MediaAsset(TimestampMixin, table=True):
    __tablename__ = "mediaasset"

    id: int | None = Field(default=None, primary_key=True)
    business_id: int = Field(foreign_key="business.id", index=True)
    wa_media_id: str | None = Field(default=None, max_length=128)
    mime_type: str = Field(default="application/octet-stream", max_length=128)
    size_bytes: int = Field(default=0)
    storage_key: str = Field(max_length=512)
    extracted_text: str = Field(default="", max_length=8000)
    structured_json: dict = Field(default_factory=dict, sa_column=Column(JSON))
