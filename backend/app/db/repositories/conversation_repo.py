from __future__ import annotations

from datetime import UTC, datetime

from sqlmodel import Session, select

from app.models import Conversation


def get_or_create(session: Session, business_id: int, contact_id: int) -> Conversation:
    existing = session.exec(
        select(Conversation).where(
            Conversation.business_id == business_id,
            Conversation.contact_id == contact_id,
        ).order_by(Conversation.id)
    ).first()
    if existing is not None:
        return existing
    conversation = Conversation(business_id=business_id, contact_id=contact_id, status="open")
    session.add(conversation)
    session.commit()
    session.refresh(conversation)
    return conversation


def get(session: Session, business_id: int, conversation_id: int) -> Conversation | None:
    conversation = session.get(Conversation, conversation_id)
    if conversation is None or conversation.business_id != business_id:
        return None
    return conversation


def set_status(session: Session, conversation: Conversation, status: str) -> Conversation:
    conversation.status = status
    session.add(conversation)
    session.commit()
    session.refresh(conversation)
    return conversation


def touch(session: Session, conversation: Conversation, when: datetime | None = None) -> Conversation:
    conversation.last_message_at = when or datetime.now(UTC)
    session.add(conversation)
    session.commit()
    session.refresh(conversation)
    return conversation


def list_recent(session: Session, business_id: int, limit: int = 20) -> list[Conversation]:
    statement = (
        select(Conversation)
        .where(Conversation.business_id == business_id)
        .order_by(Conversation.id.desc())
        .limit(max(1, min(limit, 200)))
    )
    return list(session.exec(statement).all())
