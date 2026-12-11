from __future__ import annotations

from typing import Any

from sqlmodel import Session, select

from app.models import Message


def create(session: Session, *, commit: bool = True, **fields: Any) -> Message:
    message = Message(**fields)
    session.add(message)
    session.flush()
    session.refresh(message)
    if commit:
        session.commit()
    return message


def get_by_wa_message_id(session: Session, wa_message_id: str) -> Message | None:
    return session.exec(select(Message).where(Message.wa_message_id == wa_message_id)).first()


def last_for_conversation(session: Session, conversation_id: int) -> Message | None:
    statement = (
        select(Message)
        .where(Message.conversation_id == conversation_id)
        .order_by(Message.id.desc())
        .limit(1)
    )
    return session.exec(statement).first()


def list_for_conversation(session: Session, conversation_id: int, limit: int = 50) -> list[Message]:
    statement = (
        select(Message)
        .where(Message.conversation_id == conversation_id)
        .order_by(Message.id.desc())
        .limit(max(1, min(limit, 200)))
    )
    return list(reversed(list(session.exec(statement).all())))
