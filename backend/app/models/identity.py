from __future__ import annotations

from datetime import datetime

from sqlalchemy import Column, DateTime
from sqlmodel import Field

from app.models.base import TimestampMixin, utcnow


class User(TimestampMixin, table=True):
    __tablename__ = "user"

    id: int | None = Field(default=None, primary_key=True)
    email: str = Field(index=True, unique=True, max_length=320)
    password_hash: str = Field(max_length=255)
    full_name: str = Field(max_length=200)


class Business(TimestampMixin, table=True):
    __tablename__ = "business"

    id: int | None = Field(default=None, primary_key=True)
    owner_id: int = Field(foreign_key="user.id", index=True)
    name: str = Field(max_length=200)
    slug: str = Field(index=True, unique=True, max_length=200)
    template_key: str | None = Field(default=None, max_length=64)
    status: str = Field(default="onboarding", max_length=32)


class WhatsappChannel(TimestampMixin, table=True):
    __tablename__ = "whatsappchannel"

    id: int | None = Field(default=None, primary_key=True)
    business_id: int = Field(foreign_key="business.id", index=True)
    phone_number: str = Field(max_length=32)
    phone_number_id: str = Field(index=True, unique=True, max_length=64)
    waba_id: str | None = Field(default=None, max_length=64)
    access_token: str | None = Field(default=None, max_length=1024)
    verify_token: str = Field(max_length=128)
    status: str = Field(default="pending", max_length=32)
    attached_at: datetime = Field(default_factory=utcnow, sa_column=Column(DateTime(timezone=True)))
