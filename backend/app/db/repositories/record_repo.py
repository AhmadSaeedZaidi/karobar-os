from __future__ import annotations

from datetime import UTC, datetime
from typing import Any

from sqlalchemy import func
from sqlmodel import Session, select

from app.models import Record


def list(
    session: Session,
    business_id: int,
    module_key: str,
    status: str | None = None,
    search: str | None = None,
    limit: int = 50,
) -> list[Record]:
    statement = select(Record).where(Record.business_id == business_id, Record.module_key == module_key)
    if status:
        statement = statement.where(Record.status == status)
    if search:
        pattern = f"%{search.strip().lower()}%"
        statement = statement.where(func.lower(Record.title).like(pattern))
    statement = statement.order_by(Record.id.desc()).limit(max(1, min(limit, 200)))
    return [row for row in session.exec(statement).all()]


def list_all(session: Session, business_id: int, limit: int = 500) -> list[Record]:
    statement = select(Record).where(Record.business_id == business_id).order_by(Record.id.desc()).limit(limit)
    return [row for row in session.exec(statement).all()]


def get(session: Session, business_id: int, record_id: int) -> Record | None:
    record = session.get(Record, record_id)
    if record is None or record.business_id != business_id:
        return None
    return record


def create(session: Session, *, commit: bool = True, **fields: Any) -> Record:
    record = Record(**fields)
    session.add(record)
    session.flush()
    session.refresh(record)
    if commit:
        session.commit()
    return record


def update(session: Session, record: Record, *, commit: bool = True, **fields: Any) -> Record:
    for name, value in fields.items():
        setattr(record, name, value)
    record.updated_at = datetime.now(UTC)
    session.add(record)
    session.flush()
    session.refresh(record)
    if commit:
        session.commit()
    return record


def delete_for_business(session: Session, business_id: int, *, commit: bool = True) -> None:
    for record in list_all(session, business_id):
        session.delete(record)
    if commit:
        session.commit()
