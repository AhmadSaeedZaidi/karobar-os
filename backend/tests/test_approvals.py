from __future__ import annotations

import threading
from datetime import UTC, datetime, timedelta
from typing import Any

import pytest
from sqlmodel import Session, select

from app.core.crypto import encrypt
from app.db.repositories import (
    approval_repo,
    business_repo,
    channel_repo,
    event_repo,
    message_repo,
    module_repo,
    record_repo,
    user_repo,
)
from app.models import Approval, Business, Message, Record
from app.services.approvals import executor
from app.services.approvals.executor import execute_approval
from app.services.approvals.registry import unregister_handler
from tests.conftest import onboard


class FakeWhatsAppClient:
    def __init__(self, response: dict[str, Any] | None = None, error: Exception | None = None) -> None:
        self.response = response if response is not None else {"messages": [{"id": "wamid.demo.approved"}]}
        self.error = error
        self.sent: list[tuple[str, str]] = []

    def send_text(self, to: str, text: str) -> dict[str, Any]:
        if self.error is not None:
            raise self.error
        self.sent.append((to, text))
        return self.response


def build_business(session: Any, slug: str = "demo-kiriana-approvals") -> Business:
    user = user_repo.create(session, email=f"owner-{slug}@example.com", password_hash="hash", full_name="Shop Owner")
    return business_repo.create(session, owner_id=user.id, name="Demo Kiriana", slug=slug)


def build_channel(session: Any, business: Business) -> Any:
    return channel_repo.create(
        session,
        business_id=business.id,
        phone_number="0000000000",
        phone_number_id=f"demo-channel-{business.id}",
        access_token=encrypt("demo-access-token"),
        verify_token="demo-verify-token",
        status="demo",
    )


def build_approval(
    session: Any,
    business: Business,
    kind: str,
    payload: dict[str, Any],
    summary: str = "A demo approval for the test suite",
) -> Approval:
    return approval_repo.create(
        session,
        business_id=business.id,
        kind=kind,
        title=f"Demo {kind} approval",
        summary=summary,
        payload_json=payload,
    )


def events_for(session: Any, business: Business) -> list[Any]:
    return [event for event in event_repo.list_since(session, business.id, 0, 50) if event.kind == "approval.executed"]


def messages_for(session: Any, business: Business) -> list[Message]:
    return list(session.exec(select(Message).where(Message.business_id == business.id)).all())


def test_outbound_message_sends_and_records_the_message(
    session: Any,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    business = build_business(session)
    build_channel(session, business)
    text = "Your order is ready for pickup."
    approval = build_approval(
        session,
        business,
        "outbound_message",
        {"to": "0000000002", "text": text},
        summary=text,
    )
    client = FakeWhatsAppClient()
    monkeypatch.setattr(executor, "build_client", lambda channel: client)

    result = execute_approval(session, business, approval, "owner")

    assert result["status"] == "executed"
    assert result["handler_status"] == "sent"
    assert result["to"] == "0000000002"
    assert client.sent == [("0000000002", text)]
    messages = message_repo.list_for_conversation(session, result["conversation_id"], limit=10)
    assert len(messages) == 1
    assert messages[0].direction == "outbound"
    assert messages[0].body == text
    assert messages[0].wa_message_id == "wamid.demo.approved"
    stored = approval_repo.get(session, business.id, approval.id)
    assert stored is not None
    assert stored.status == "approved"
    approval_events = events_for(session, business)
    assert len(approval_events) == 1
    assert approval_events[0].actor == "owner"
    assert approval_events[0].payload_json["outcome"] == "success"


def test_outbound_message_failure_stores_an_error_result(
    session: Any,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    business = build_business(session, "demo-kiriana-approvals-fail")
    build_channel(session, business)
    text = "This message will not go out."
    approval = build_approval(
        session,
        business,
        "outbound_message",
        {"to": "0000000003", "text": text},
        summary=text,
    )
    monkeypatch.setattr(
        executor,
        "build_client",
        lambda channel: FakeWhatsAppClient(error=RuntimeError("cloud api is unreachable")),
    )

    result = execute_approval(session, business, approval, "owner")

    assert result["status"] == "error"
    assert "cloud api is unreachable" in result["error"]
    assert approval.result_json == result
    stored = approval_repo.get(session, business.id, approval.id)
    assert stored is not None
    assert stored.status == "failed"
    approval_events = events_for(session, business)
    assert len(approval_events) == 1
    assert approval_events[0].payload_json["outcome"] == "error"


def test_the_approved_text_is_the_text_that_is_sent(
    session: Any,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    business = build_business(session, "demo-kiriana-approvals-approved-text")
    build_channel(session, business)
    text = "Your order is ready for pickup."
    approval = build_approval(
        session,
        business,
        "outbound_message",
        {"to": "0000000004", "text": text},
        summary=text,
    )
    client = FakeWhatsAppClient()
    monkeypatch.setattr(executor, "build_client", lambda channel: client)

    result = execute_approval(session, business, approval, "owner")

    assert result["status"] == "executed"
    assert client.sent == [("0000000004", text)]


def test_a_message_that_does_not_match_the_approved_text_is_refused(
    session: Any,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    business = build_business(session, "demo-kiriana-approvals-text-drift")
    build_channel(session, business)
    approval = build_approval(
        session,
        business,
        "outbound_message",
        {"to": "0000000005", "text": "The full queued message that the owner never saw."},
        summary="A short summary of the message",
    )
    client = FakeWhatsAppClient()
    monkeypatch.setattr(executor, "build_client", lambda channel: client)

    result = execute_approval(session, business, approval, "owner")

    assert result["status"] == "error"
    assert client.sent == []
    stored = approval_repo.get(session, business.id, approval.id)
    assert stored is not None
    assert stored.status == "failed"


def test_the_outbound_message_row_is_committed_before_the_message_is_sent(
    session: Any,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    business = build_business(session, "demo-kiriana-approvals-order")
    build_channel(session, business)
    text = "Your parcel is on the way."
    approval = build_approval(
        session,
        business,
        "outbound_message",
        {"to": "0000000006", "text": text},
        summary=text,
    )
    monkeypatch.setattr(
        executor,
        "build_client",
        lambda channel: FakeWhatsAppClient(error=RuntimeError("the cloud api is unreachable")),
    )

    result = execute_approval(session, business, approval, "owner")

    assert result["status"] == "error"
    assert "the cloud api is unreachable" in result["error"]
    stored_messages = messages_for(session, business)
    assert len(stored_messages) == 1
    assert stored_messages[0].body == text
    assert stored_messages[0].wa_message_id is None


def test_a_failed_message_write_keeps_the_message_unsent(
    session: Any,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    business = build_business(session, "demo-kiriana-approvals-write-fail")
    build_channel(session, business)
    text = "This message must not go out."
    approval = build_approval(
        session,
        business,
        "outbound_message",
        {"to": "0000000007", "text": text},
        summary=text,
    )
    client = FakeWhatsAppClient()
    monkeypatch.setattr(executor, "build_client", lambda channel: client)

    class BrokenMessageRepo:
        @staticmethod
        def create(*args: Any, **kwargs: Any) -> Any:
            raise RuntimeError("the message store is unavailable")

    monkeypatch.setattr(executor, "message_repo", BrokenMessageRepo())

    result = execute_approval(session, business, approval, "owner")

    assert result["status"] == "error"
    assert "the message store is unavailable" in result["error"]
    assert client.sent == []


def test_stock_adjustment_applies_the_queued_deltas(session: Any) -> None:
    business = build_business(session, "demo-kiriana-approvals-stock")
    record_repo.create(
        session,
        business_id=business.id,
        module_key="inventory",
        title="Basmati Rice 5kg (demo item)",
        status="in_stock",
        data_json={
            "sku": "KIR-1001",
            "name": "Basmati Rice 5kg (demo item)",
            "qty": 24,
            "unit": "bag",
            "reorder_level": 10,
        },
    )
    approval = build_approval(
        session,
        business,
        "stock_adjustment",
        {"module_key": "inventory", "deltas": [{"sku": "KIR-1001", "delta": 6, "unit": "bag", "rate": 1850}]},
    )

    result = execute_approval(session, business, approval, "owner")

    assert result["status"] == "executed"
    assert result["handler_status"] == "applied"
    assert result["count"] == 1
    assert result["applied"][0]["qty_before"] == 24.0
    assert result["applied"][0]["qty_after"] == 30.0
    records = record_repo.list(session, business.id, "inventory")
    assert records[0].data_json["qty"] == 30.0
    assert records[0].data_json["price"] == 1850.0
    assert records[0].status == "in_stock"


def test_stock_adjustment_accepts_the_flat_payload_the_agent_queues(session: Any) -> None:
    business = build_business(session, "demo-kirania-approvals-stock-flat")
    module_repo.create(
        session,
        business_id=business.id,
        key="inventory",
        title="Inventory",
        kind="table",
        fields_json=[
            {"key": "sku", "label": "SKU", "type": "text"},
            {"key": "name", "label": "Item", "type": "text"},
            {"key": "qty", "label": "In stock", "type": "number"},
            {"key": "unit", "label": "Unit", "type": "text"},
            {"key": "status", "label": "Status", "type": "select", "options": ["in_stock", "low", "out_of_stock"]},
        ],
        config_json={"primary_field": "name"},
        position=0,
    )
    record_repo.create(
        session,
        business_id=business.id,
        module_key="inventory",
        title="Cooking Oil 3L (demo item)",
        status="low",
        data_json={
            "sku": "KIR-1002",
            "name": "Cooking Oil 3L (demo item)",
            "qty": 9,
            "unit": "bottle",
            "reorder_level": 12,
        },
    )
    approval = build_approval(
        session,
        business,
        "stock_adjustment",
        {"sku": "KIR-1002", "delta": 6, "reason": "supplier delivery", "module": "inventory", "threshold": 25},
    )

    result = execute_approval(session, business, approval, "owner")

    assert result["status"] == "executed"
    assert result["count"] == 1
    assert result["applied"][0]["qty_after"] == 15.0
    assert result["reason"] == "supplier delivery"
    records = record_repo.list(session, business.id, "inventory")
    assert records[0].data_json["qty"] == 15.0
    assert records[0].status == "in_stock"


def test_stock_adjustment_never_creates_a_record_for_an_unknown_item(session: Any) -> None:
    business = build_business(session, "demo-kiriana-approvals-stock-new")
    approval = build_approval(
        session,
        business,
        "stock_adjustment",
        {"deltas": [{"item": "Ghee 1kg (demo item)", "delta": 4, "unit": "jar"}]},
    )

    result = execute_approval(session, business, approval, "owner")

    assert result["status"] == "error"
    assert "no inventory item" in result["error"]
    assert record_repo.list_all(session, business.id) == []
    stored = approval_repo.get(session, business.id, approval.id)
    assert stored is not None
    assert stored.status == "failed"


def test_stock_adjustment_does_not_match_a_partial_item_name(session: Any) -> None:
    business = build_business(session, "demo-kiriana-approvals-stock-partial")
    created = record_repo.create(
        session,
        business_id=business.id,
        module_key="inventory",
        title="Basmati Rice 5kg",
        status="in_stock",
        data_json={"sku": "KIR-1003", "name": "Basmati Rice 5kg", "qty": 20},
    )
    approval = build_approval(
        session,
        business,
        "stock_adjustment",
        {"module_key": "inventory", "deltas": [{"sku": "Rice 5kg", "delta": 5}]},
    )

    result = execute_approval(session, business, approval, "owner")

    assert result["status"] == "error"
    assert "no inventory item" in result["error"]
    stored_record = record_repo.get(session, business.id, created.id)
    assert stored_record is not None
    assert stored_record.data_json["qty"] == 20
    assert len(record_repo.list_all(session, business.id)) == 1


def test_stock_adjustment_finds_an_item_beyond_the_repository_row_cap(session: Any) -> None:
    business = build_business(session, "demo-kiriana-approvals-stock-cap")
    oldest_id = None
    for index in range(205):
        created = record_repo.create(
            session,
            commit=False,
            business_id=business.id,
            module_key="inventory",
            title=f"Item {index:03d}",
            status="in_stock",
            data_json={"sku": f"SKU-{index:04d}", "name": f"Item {index:03d}", "qty": 10},
        )
        if index == 0:
            oldest_id = created.id
    session.commit()
    approval = build_approval(
        session,
        business,
        "stock_adjustment",
        {"module_key": "inventory", "deltas": [{"sku": "SKU-0000", "delta": 5}]},
    )

    result = execute_approval(session, business, approval, "owner")

    assert result["status"] == "executed"
    assert result["applied"][0]["qty_after"] == 15.0
    assert len(record_repo.list_all(session, business.id)) == 205
    oldest = record_repo.get(session, business.id, oldest_id)
    assert oldest is not None
    assert oldest.data_json["qty"] == 15.0


def test_stock_adjustment_rejects_a_delta_without_a_quantity(session: Any) -> None:
    business = build_business(session, "demo-kiriana-approvals-stock-bad")
    approval = build_approval(session, business, "stock_adjustment", {"deltas": [{"item": "Sugar", "delta": 0}]})

    result = execute_approval(session, business, approval, "owner")

    assert result["status"] == "error"
    assert approval.result_json == result
    assert record_repo.list_all(session, business.id) == []


def test_record_change_creates_a_module_record(session: Any) -> None:
    business = build_business(session, "demo-kiriana-approvals-create")
    approval = build_approval(
        session,
        business,
        "record_change",
        {
            "action": "create",
            "module_key": "supplier_reorders",
            "title": "Metro Wholesale (demo supplier)",
            "data": {"item": "Cooking Oil 3L (demo item)", "qty": 24},
        },
    )

    result = execute_approval(session, business, approval, "owner")

    assert result["status"] == "executed"
    assert result["action"] == "create"
    records = record_repo.list(session, business.id, "supplier_reorders")
    assert len(records) == 1
    assert records[0].data_json["item"] == "Cooking Oil 3L (demo item)"


def test_record_change_updates_a_module_record(session: Any) -> None:
    business = build_business(session, "demo-kiriana-approvals-update")
    created = record_repo.create(
        session,
        business_id=business.id,
        module_key="supplier_reorders",
        title="Metro Wholesale (demo supplier)",
        status="draft",
        data_json={"item": "Cooking Oil 3L (demo item)", "qty": 24},
    )
    approval = build_approval(
        session,
        business,
        "record_change",
        {
            "action": "update",
            "module_key": "supplier_reorders",
            "record_id": created.id,
            "status": "ordered",
            "data": {"qty": 30},
        },
    )

    result = execute_approval(session, business, approval, "owner")

    assert result["status"] == "executed"
    assert result["action"] == "update"
    assert result["record_id"] == created.id
    records = record_repo.list(session, business.id, "supplier_reorders")
    assert records[0].status == "ordered"
    assert records[0].data_json["qty"] == 30
    assert records[0].data_json["item"] == "Cooking Oil 3L (demo item)"


def test_custom_records_the_decision_without_side_effects(session: Any) -> None:
    business = build_business(session, "demo-kiriana-approvals-custom")
    approval = build_approval(session, business, "custom", {"note": "nothing to do"})

    result = execute_approval(session, business, approval, "owner")

    assert result["status"] == "executed"
    assert result["handler_status"] == "recorded"
    assert result["kind"] == "custom"
    assert record_repo.list_all(session, business.id) == []
    approval_events = events_for(session, business)
    assert len(approval_events) == 1
    assert approval_events[0].payload_json["outcome"] == "success"


def test_unknown_kind_names_the_registered_kinds(session: Any) -> None:
    business = build_business(session, "demo-kiriana-approvals-unknown")
    approval = build_approval(session, business, "not_a_real_kind", {"value": 1})

    result = execute_approval(session, business, approval, "owner")

    assert result["status"] == "error"
    assert "not_a_real_kind" in result["error"]
    assert "outbound_message" in result["error"]
    assert "stock_adjustment" in result["error"]
    assert "record_change" in result["error"]
    assert "custom" in result["error"]
    assert approval.result_json == result
    stored = approval_repo.get(session, business.id, approval.id)
    assert stored is not None
    assert stored.status == "failed"
    approval_events = events_for(session, business)
    assert len(approval_events) == 1
    assert approval_events[0].payload_json["outcome"] == "error"


def test_a_failing_handler_leaves_the_approval_failed_and_a_second_attempt_can_succeed(session: Any) -> None:
    business = build_business(session, "demo-kiriana-approvals-retry")
    attempts: list[str] = []

    def flaky_handler(session_arg: Any, business_arg: Business, approval_arg: Approval, actor: str) -> dict[str, Any]:
        attempts.append(actor)
        if len(attempts) == 1:
            raise RuntimeError("the first attempt failed")
        return {"status": "applied", "kind": "flaky_demo"}

    executor.register_handler("flaky_demo", flaky_handler)
    try:
        approval = build_approval(session, business, "flaky_demo", {})

        first = execute_approval(session, business, approval, "owner")

        assert first["status"] == "error"
        assert "the first attempt failed" in first["error"]
        failed = approval_repo.get(session, business.id, approval.id)
        assert failed is not None
        assert failed.status == "failed"
        assert failed.result_json["status"] == "error"

        second = execute_approval(session, business, failed, "owner")

        assert second["status"] == "executed"
        assert second["handler_status"] == "applied"
        approved = approval_repo.get(session, business.id, approval.id)
        assert approved is not None
        assert approved.status == "approved"
        assert approved.result_json["status"] == "executed"
    finally:
        unregister_handler("flaky_demo")
    assert len(attempts) == 2


def test_a_handler_that_breaks_the_session_leaves_the_approval_failed(session: Any) -> None:
    business = build_business(session, "demo-kiriana-approvals-broken")
    existing = record_repo.create(
        session,
        business_id=business.id,
        module_key="inventory",
        title="Existing item",
        status="in_stock",
        data_json={"sku": "KIR-9001", "qty": 3},
    )

    def broken_handler(session_arg: Any, business_arg: Business, approval_arg: Approval, actor: str) -> dict[str, Any]:
        session_arg.add(
            Record(
                id=existing.id,
                business_id=business_arg.id,
                module_key="inventory",
                title="Duplicate item",
                status="new",
                data_json={},
            )
        )
        session_arg.flush()
        return {"status": "applied", "kind": "broken_demo"}

    executor.register_handler("broken_demo", broken_handler)
    try:
        approval = build_approval(session, business, "broken_demo", {})

        result = execute_approval(session, business, approval, "owner")
    finally:
        unregister_handler("broken_demo")

    assert result["status"] == "error"
    assert "IntegrityError" in result["error"]
    stored = approval_repo.get(session, business.id, approval.id)
    assert stored is not None
    assert stored.status == "failed"
    assert stored.result_json["status"] == "error"
    assert len(record_repo.list_all(session, business.id)) == 1


def test_an_approval_that_is_already_executing_cannot_be_claimed(session: Any) -> None:
    business = build_business(session, "demo-kiriana-approvals-running")
    approval = build_approval(session, business, "custom", {"note": "already running"})
    approval.status = "executing"
    approval.decided_at = datetime.now(UTC)
    session.add(approval)
    session.commit()

    result = execute_approval(session, business, approval, "owner")

    assert result["status"] == "error"
    assert result["error_code"] == "approval_conflict"
    stored = approval_repo.get(session, business.id, approval.id)
    assert stored is not None
    assert stored.status == "executing"


def test_a_stale_executing_approval_is_not_run_again_but_can_be_approved_again(
    session: Any,
) -> None:
    business = build_business(session, "demo-kiriana-approvals-stale")
    approval = build_approval(session, business, "custom", {"note": "stuck"})
    approval.status = "executing"
    approval.decided_at = datetime.now(UTC) - timedelta(seconds=3600)
    session.add(approval)
    session.commit()

    first = execute_approval(session, business, approval, "owner")

    assert first["status"] == "error"
    assert first["error_code"] == "approval_conflict"
    stored = approval_repo.get(session, business.id, approval.id)
    assert stored is not None
    assert stored.status == "failed"

    second = execute_approval(session, business, stored, "owner")

    assert second["status"] == "executed"
    approved = approval_repo.get(session, business.id, approval.id)
    assert approved is not None
    assert approved.status == "approved"


def test_two_concurrent_approvals_of_the_same_row_execute_the_action_once(
    engine: Any,
    session: Any,
) -> None:
    business = build_business(session, "demo-kiriana-approvals-concurrent")
    approval = build_approval(session, business, "concurrent_demo", {"value": 1})
    approval_id = approval.id
    business_id = business.id
    started = threading.Event()
    release = threading.Event()
    calls: list[int] = []

    def handler(session_arg: Any, business_arg: Business, approval_arg: Approval, actor: str) -> dict[str, Any]:
        calls.append(approval_arg.id)
        started.set()
        release.wait(10)
        return {"status": "applied", "kind": "concurrent_demo"}

    executor.register_handler("concurrent_demo", handler)
    results: dict[str, Any] = {}

    def run(name: str) -> None:
        with Session(engine) as other:
            row = other.get(Approval, approval_id)
            other_business = other.get(Business, business_id)
            assert row is not None
            assert other_business is not None
            results[name] = execute_approval(other, other_business, row, "owner")

    try:
        worker = threading.Thread(target=run, args=("first",))
        worker.start()
        assert started.wait(10)
        run("second")
        release.set()
        worker.join(10)
        assert not worker.is_alive()
    finally:
        release.set()
        unregister_handler("concurrent_demo")

    assert len(calls) == 1
    assert results["first"]["status"] == "executed"
    assert results["second"]["status"] == "error"
    assert results["second"]["error_code"] == "approval_conflict"
    session.expire_all()
    stored = approval_repo.get(session, business_id, approval_id)
    assert stored is not None
    assert stored.status == "approved"


def test_a_new_kind_can_be_registered_without_touching_the_dispatcher(
    session: Any,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    business = build_business(session, "demo-kiriana-approvals-registry")

    def handler(session_arg: Any, business_arg: Business, approval_arg: Approval, actor: str) -> dict[str, Any]:
        return {"status": "applied", "kind": "demo_kind", "actor": actor}

    executor.register_handler("demo_kind", handler)
    try:
        approval = build_approval(session, business, "demo_kind", {})
        result = execute_approval(session, business, approval, "owner")
        assert result["status"] == "executed"
        assert result["kind"] == "demo_kind"
    finally:
        unregister_handler("demo_kind")


def test_decide_endpoint_marks_a_failed_execution_as_failed(
    client: Any,
    session: Any,
) -> None:
    payload = onboard(client)
    business_id = int(payload["business"]["id"])
    business = session.get(Business, business_id)
    assert business is not None
    approval = build_approval(session, business, "not_a_real_kind", {})

    response = client.post(f"/api/v1/approvals/{approval.id}/decide", json={"decision": "approve"})

    assert response.status_code == 200, response.text
    body = response.json()
    assert body["approval"]["status"] == "failed"
    assert body["result"]["status"] == "error"
    assert "not_a_real_kind" in body["result"]["error"]
    session.expire_all()
    stored = approval_repo.get(session, business_id, approval.id)
    assert stored is not None
    assert stored.status == "failed"
    assert stored.result_json["status"] == "error"
    assert "not_a_real_kind" in stored.result_json["error"]


def test_decide_endpoint_lets_a_failed_approval_be_approved_again(
    client: Any,
    session: Any,
) -> None:
    payload = onboard(client)
    business_id = int(payload["business"]["id"])
    business = session.get(Business, business_id)
    assert business is not None
    attempts: list[str] = []

    def flaky_handler(session_arg: Any, business_arg: Business, approval_arg: Approval, actor: str) -> dict[str, Any]:
        attempts.append(actor)
        if len(attempts) == 1:
            raise RuntimeError("the first attempt failed")
        return {"status": "applied", "kind": "flaky_demo"}

    executor.register_handler("flaky_demo", flaky_handler)
    try:
        approval = build_approval(session, business, "flaky_demo", {})

        first = client.post(f"/api/v1/approvals/{approval.id}/decide", json={"decision": "approve"})
        assert first.status_code == 200, first.text
        assert first.json()["approval"]["status"] == "failed"

        second = client.post(f"/api/v1/approvals/{approval.id}/decide", json={"decision": "approve"})
        assert second.status_code == 200, second.text
        assert second.json()["approval"]["status"] == "approved"
        assert second.json()["result"]["status"] == "executed"
    finally:
        unregister_handler("flaky_demo")
    assert len(attempts) == 2


def test_decide_endpoint_returns_409_for_an_already_decided_approval(
    client: Any,
    session: Any,
) -> None:
    payload = onboard(client)
    business_id = int(payload["business"]["id"])
    business = session.get(Business, business_id)
    assert business is not None
    approval = build_approval(session, business, "custom", {})
    approval.status = "approved"
    session.add(approval)
    session.commit()

    response = client.post(f"/api/v1/approvals/{approval.id}/decide", json={"decision": "approve"})

    assert response.status_code == 409, response.text


def test_decide_endpoint_returns_409_while_the_approval_is_executing(
    client: Any,
    session: Any,
) -> None:
    payload = onboard(client)
    business_id = int(payload["business"]["id"])
    business = session.get(Business, business_id)
    assert business is not None
    approval = build_approval(session, business, "custom", {})
    approval.status = "executing"
    approval.decided_at = datetime.now(UTC)
    session.add(approval)
    session.commit()

    response = client.post(f"/api/v1/approvals/{approval.id}/decide", json={"decision": "approve"})

    assert response.status_code == 409, response.text


def test_decide_endpoint_rejects_without_executing(
    client: Any,
    session: Any,
) -> None:
    payload = onboard(client)
    business_id = int(payload["business"]["id"])
    business = session.get(Business, business_id)
    assert business is not None
    approval = build_approval(session, business, "custom", {})

    response = client.post(f"/api/v1/approvals/{approval.id}/decide", json={"decision": "reject", "note": "not now"})

    assert response.status_code == 200, response.text
    body = response.json()
    assert body["approval"]["status"] == "rejected"
    assert body["approval"]["decision_note"] == "not now"
    session.expire_all()
    stored = approval_repo.get(session, business_id, approval.id)
    assert stored is not None
    assert stored.status == "rejected"
