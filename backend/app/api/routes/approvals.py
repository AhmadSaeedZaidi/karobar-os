from __future__ import annotations

from fastapi import APIRouter, HTTPException, status

from app.api.deps import CurrentBusiness, SessionDep
from app.api.payloads import approval_payload
from app.api.schemas import ApprovalOut, DecideRequest, DecisionResponse
from app.db.repositories import approval_repo
from app.services import dispatch
from app.services.events import emit

router = APIRouter(tags=["approvals"])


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
    if approval.status != "pending":
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Approval has already been decided")
    decision_status = "approved" if payload.decision == "approve" else "rejected"
    result: dict = {}
    if decision_status == "approved":
        result = dispatch.run_approval(session, business, approval)
    decided = approval_repo.decide(session, approval, decision_status, payload.note, result)
    emit(
        session,
        business.id,
        "approval.decided",
        "owner",
        f"Approval {decision_status}: {decided.title}",
        payload.note or "",
        {"approval_id": decided.id, "kind": decided.kind, "decision": decision_status},
    )
    return DecisionResponse(approval=ApprovalOut(**approval_payload(decided)), result=result)
