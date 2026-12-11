from __future__ import annotations

from datetime import UTC, datetime, timedelta
from typing import Any

from app.db.repositories import approval_repo, event_repo
from app.models import Approval, Business
from app.services.approvals import executor
from app.services.approvals.executor import execute_approval
from app.services.approvals.lifecycle import STALE_EXECUTION_ERROR
from app.services.approvals.registry import unregister_handler
from tests.conftest import onboard
from tests.test_approvals import build_approval, build_business


def test_a_stale_execution_is_never_run_again(session: Any) -> None:
    business = build_business(session, "demo-kiriana-approvals-stale-run")
    calls: list[int] = []

    def handler(
        session_arg: Any,
        business_arg: Business,
        approval_arg: Approval,
        actor: str,
    ) -> dict[str, Any]:
        calls.append(approval_arg.id)
        return {"status": "applied", "kind": "stale_demo"}

    executor.register_handler("stale_demo", handler)
    try:
        approval = build_approval(session, business, "stale_demo", {"note": "stuck"})
        approval.status = "executing"
        approval.decided_at = datetime.now(UTC) - timedelta(seconds=3600)
        session.add(approval)
        session.commit()

        result = execute_approval(session, business, approval, "owner")
    finally:
        unregister_handler("stale_demo")

    assert result["status"] == "error"
    assert result["error_code"] == "approval_conflict"
    assert result["error"] == STALE_EXECUTION_ERROR
    assert calls == []
    stored = approval_repo.get(session, business.id, approval.id)
    assert stored is not None
    assert stored.status == "failed"
    assert stored.result_json["error"] == STALE_EXECUTION_ERROR
    events = [
        event
        for event in event_repo.list_since(session, business.id, 0, 50)
        if event.kind == "approval.executed"
    ]
    assert len(events) == 1
    assert events[0].payload_json["outcome"] == "error"
    assert STALE_EXECUTION_ERROR in events[0].detail


def test_the_decide_endpoint_answers_409_for_a_stale_execution(
    client: Any,
    session: Any,
) -> None:
    payload = onboard(client)
    tenant = int(payload["business"]["id"])
    business = session.get(Business, tenant)
    assert business is not None
    approval = build_approval(session, business, "custom", {"note": "stuck"})
    approval.status = "executing"
    approval.decided_at = datetime.now(UTC) - timedelta(seconds=3600)
    session.add(approval)
    session.commit()

    response = client.post(f"/api/v1/approvals/{approval.id}/decide", json={"decision": "approve"})

    assert response.status_code == 409, response.text
    session.expire_all()
    stored = approval_repo.get(session, tenant, approval.id)
    assert stored is not None
    assert stored.status == "failed"
    assert STALE_EXECUTION_ERROR in stored.result_json["error"]
