from __future__ import annotations

from fastapi import APIRouter, HTTPException, status
from sqlmodel import Session

from app.api.deps import CurrentBusiness, SessionDep
from app.api.payloads import approval_payload
from app.api.schemas import ApprovalOut, DecideRequest, DecisionResponse
from app.db.repositories import approval_repo
from app.models import Approval, Business
from app.services import dispatch
from app.services.approvals.lifecycle import (
    CONFLICT_ERROR_CODE,
    DECIDED_STATUSES,
    NOTE_MAX_LENGTH,
    STATUS_APPROVED,
    STATUS_FAILED,
    finalize_approval,
    reject_approval,
)
from app.services.approvals.orders import cancel_order, order_from_payload
from app.services.events import emit

router = APIRouter(tags=["approvals"])

EVENT_DECIDED = "approval.decided"


def _cancel_order(session: Session, business: Business, approval: Approval) -> None:
    info = order_from_payload(approval.payload_json)
    if not info:
        return
    try:
        cancel_order(session, business, info)
    except Exception:
        try:
            session.rollback()
        except Exception:
            pass


def _mark_failed(session: Session, business: Business, approval: Approval, message: str) -> None:
    try:
        finalize_approval(
            session,
            business,
            approval.id,
            STATUS_FAILED,
            {"status": "error", "kind": approval.kind, "error": message},
        )
    except Exception:
        try:
            session.rollback()
        except Exception:
            pass


def _emit_decided(
    session: Session,
    business: Business,
    approval: Approval,
    decision: str,
    note: str,
) -> None:
    emit(
        session,
        business.id,
        EVENT_DECIDED,
        "owner",
        f"Approval {decision}: {approval.title}",
        note,
        {
            "approval_id": approval.id,
            "kind": approval.kind,
            "decision": decision,
            "status": approval.status,
        },
    )


@router.post("/approvals/{approval_id}/decide", response_model=DecisionResponse)
def decide_approval(
    approval_id: int,
    payload: DecideRequest,
    business: CurrentBusiness,
    session: SessionDep,
) -> DecisionResponse:
    approval = approval_repo.get(session, business.id, approval_id)
    if approval is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Approval not found")
    if approval.status in DECIDED_STATUSES:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Approval has already been decided")
    note = (payload.note or "")[:NOTE_MAX_LENGTH]
    if payload.decision == "reject":
        if not reject_approval(session, business, approval, note or None):
            raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Approval has already been decided")
        _cancel_order(session, business, approval)
        _emit_decided(session, business, approval, "rejected", note)
        return DecisionResponse(approval=ApprovalOut(**approval_payload(approval)), result={})
    result = dispatch.run_approval(session, business, approval)
    if not isinstance(result, dict):
        result = {"status": "error", "error": "the approval executor did not return a result"}
    if result.get("error_code") == CONFLICT_ERROR_CODE:
        detail = str(result.get("error") or "Approval is already being executed")
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=detail)
    if result.get("status") != "executed" and approval.status not in (STATUS_APPROVED, STATUS_FAILED):
        _mark_failed(
            session,
            business,
            approval,
            str(result.get("error") or "the approval could not be executed"),
        )
    _emit_decided(session, business, approval, "approved", note)
    return DecisionResponse(approval=ApprovalOut(**approval_payload(approval)), result=result)
