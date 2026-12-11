from __future__ import annotations

from typing import Any

from sqlmodel import Session

from app.db.repositories import event_repo
from app.models import Event


def emit(
    session: Session,
    business_id: int,
    kind: str,
    actor: str,
    title: str,
    detail: str = "",
    payload: dict[str, Any] | None = None,
) -> Event:
    return event_repo.append(session, business_id, kind, actor, title, detail, payload)


def latest_cursor(session: Session, business_id: int) -> int:
    return event_repo.latest_id(session, business_id)


def since(session: Session, business_id: int, cursor: int, limit: int = 100) -> list[Event]:
    return event_repo.list_since(session, business_id, cursor, limit)
