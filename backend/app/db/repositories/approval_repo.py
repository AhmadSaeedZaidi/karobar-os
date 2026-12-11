from __future__ import annotations

from datetime import UTC, datetime
from typing import Any

from sqlmodel import Session, select

from app.models import Approval


def create(session: Session, *, commit: bool = True, **fields: Any) -> Approval:
    approval = Approval(**fields)
    session.add(approval)
    session.flush()
    session.refresh(approval)
    if commit:
        session.commit()
    return approval


def list_pending(session: Session, business_id: int) -> list[Approval]:
    statement = (
        select(Approval)
        .where(Approval.business_id == business_id, Approval.status == "pending")
        .order_by(Approval.id.desc())
    )
    return list(session.exec(statement).all())


def list_all(session: Session, business_id: int, limit: int = 100) -> list[Approval]:
    statement = select(Approval).where(Approval.business_id == business_id).order_by(Approval.id.desc()).limit(limit)
    return list(session.exec(statement).all())


def get(session: Session, business_id: int, approval_id: int) -> Approval | None:
    approval = session.get(Approval, approval_id)
    if approval is None or approval.business_id != business_id:
        return None
    return approval


def decide(
    session: Session,
    approval: Approval,
    status: str,
    note: str | None = None,
    result: dict | None = None,
    *,
    commit: bool = True,
) -> Approval:
    approval.status = status
    approval.decision_note = note
    if result is not None:
        approval.result_json = result
    approval.decided_at = datetime.now(UTC)
    session.add(approval)
    session.flush()
    session.refresh(approval)
    if commit:
        session.commit()
    return approval
