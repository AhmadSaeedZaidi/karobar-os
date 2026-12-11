from __future__ import annotations

from typing import Any

from sqlmodel import Session, select

from app.models import WhatsappChannel


def get_by_phone_number_id(session: Session, phone_number_id: str) -> WhatsappChannel | None:
    return session.exec(select(WhatsappChannel).where(WhatsappChannel.phone_number_id == phone_number_id)).first()


def get_by_business(session: Session, business_id: int) -> WhatsappChannel | None:
    statement = (
        select(WhatsappChannel)
        .where(WhatsappChannel.business_id == business_id)
        .order_by(WhatsappChannel.id)
    )
    return session.exec(statement).first()


def create(session: Session, *, commit: bool = True, **fields: Any) -> WhatsappChannel:
    channel = WhatsappChannel(**fields)
    session.add(channel)
    session.flush()
    session.refresh(channel)
    if commit:
        session.commit()
    return channel


def update(session: Session, channel: WhatsappChannel, *, commit: bool = True, **fields: Any) -> WhatsappChannel:
    for name, value in fields.items():
        setattr(channel, name, value)
    session.add(channel)
    session.flush()
    session.refresh(channel)
    if commit:
        session.commit()
    return channel
