from __future__ import annotations

from datetime import UTC, datetime, timedelta
from typing import Any

from sqlalchemy import and_, or_, update
from sqlmodel import Session

from app.models import Approval, Business

STATUS_PENDING = "pending"
STATUS_EXECUTING = "executing"
STATUS_APPROVED = "approved"
STATUS_REJECTED = "rejected"
STATUS_FAILED = "failed"
CLAIMABLE_STATUSES = (STATUS_PENDING, STATUS_FAILED)
DECIDED_STATUSES = (STATUS_APPROVED, STATUS_REJECTED)
STALE_EXECUTION_SECONDS = 300
CONFLICT_ERROR_CODE = "approval_conflict"
NOTE_MAX_LENGTH = 2000


def _now() -> datetime:
    return datetime.now(UTC)


def _changed_rows(session: Session, statement: Any) -> int:
    outcome = session.exec(statement)
    rowcount = getattr(outcome, "rowcount", 0)
    return int(rowcount or 0)


def claim_approval(
    session: Session,
    business: Business,
    approval: Approval,
    note: str | None = None,
) -> bool:
    approval_id = approval.id
    if approval_id is None:
        return False
    now = _now()
    stale_before = now - timedelta(seconds=STALE_EXECUTION_SECONDS)
    values: dict[str, Any] = {"status": STATUS_EXECUTING, "decided_at": now}
    if note:
        values["decision_note"] = note[:NOTE_MAX_LENGTH]
    statement = (
        update(Approval)
        .where(
            Approval.id == approval_id,
            Approval.business_id == business.id,
            or_(
                Approval.status.in_(CLAIMABLE_STATUSES),
                and_(
                    Approval.status == STATUS_EXECUTING,
                    Approval.decided_at.is_not(None),
                    Approval.decided_at < stale_before,
                ),
            ),
        )
        .values(**values)
    )
    changed = _changed_rows(session, statement)
    session.commit()
    return changed == 1


def reject_approval(
    session: Session,
    business: Business,
    approval: Approval,
    note: str | None = None,
) -> bool:
    approval_id = approval.id
    if approval_id is None:
        return False
    statement = (
        update(Approval)
        .where(
            Approval.id == approval_id,
            Approval.business_id == business.id,
            Approval.status.in_(CLAIMABLE_STATUSES),
        )
        .values(
            status=STATUS_REJECTED,
            decided_at=_now(),
            decision_note=note[:NOTE_MAX_LENGTH] if note else None,
        )
    )
    changed = _changed_rows(session, statement)
    session.commit()
    return changed == 1


def finalize_approval(
    session: Session,
    business: Business,
    approval_id: int,
    status: str,
    result: dict[str, Any],
) -> bool:
    statement = (
        update(Approval)
        .where(Approval.id == approval_id, Approval.business_id == business.id)
        .values(status=status, result_json=result)
    )
    changed = _changed_rows(session, statement)
    session.commit()
    return changed == 1
