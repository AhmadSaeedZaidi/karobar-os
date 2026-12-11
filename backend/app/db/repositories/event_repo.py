from __future__ import annotations

from sqlmodel import Session, select

from app.models import Event


def append(
    session: Session,
    business_id: int,
    kind: str,
    actor: str,
    title: str,
    detail: str = "",
    payload: dict | None = None,
) -> Event:
    event = Event(
        business_id=business_id,
        kind=kind,
        actor=actor,
        title=title,
        detail=detail,
        payload_json=payload or {},
    )
    session.add(event)
    session.commit()
    session.refresh(event)
    return event


def list_since(session: Session, business_id: int, since_id: int, limit: int = 100) -> list[Event]:
    statement = (
        select(Event)
        .where(Event.business_id == business_id, Event.id > since_id)
        .order_by(Event.id)
        .limit(max(1, min(limit, 500)))
    )
    return list(session.exec(statement).all())


def latest_id(session: Session, business_id: int) -> int:
    statement = select(Event).where(Event.business_id == business_id).order_by(Event.id.desc()).limit(1)
    event = session.exec(statement).first()
    return event.id if event is not None else 0
