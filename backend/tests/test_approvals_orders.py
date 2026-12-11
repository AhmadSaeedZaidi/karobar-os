from __future__ import annotations

from typing import Any

from sqlmodel import select

from app.db.repositories import approval_repo, record_repo
from app.models import Approval, Business
from app.services.agent.tools import execute_tool
from app.services.approvals.executor import execute_approval
from tests.conftest import business_id, onboard
from tests.test_agent_support import build_business, build_chat, tool_context


def bulk_rice(session: Any, business: Business, qty: int = 500) -> Any:
    return record_repo.create(
        session,
        business_id=business.id,
        module_key="inventory",
        title="Bulk Rice 5kg",
        status="in_stock",
        data_json={
            "sku": "BULK-1",
            "name": "Bulk Rice 5kg",
            "qty": qty,
            "unit": "bag",
            "price": 1850,
        },
    )


def queue_large_order(session: Any, business: Business) -> dict[str, Any]:
    contact, conversation, message = build_chat(session, business)
    context = tool_context(session, business, contact, conversation, message)
    bulk_rice(session, business)
    return execute_tool(
        "create_order",
        context,
        {"customer_name": "Demo Customer", "items": [{"sku": "BULK-1", "qty": 100}]},
    )


def test_a_large_order_writes_the_order_and_queues_one_approval(session: Any) -> None:
    business = build_business(session, "Demo Kiriana", "demo-kiriana-order-approval")

    result = queue_large_order(session, business)

    assert result["status"] == "pending_approval"
    assert result["approval_id"]
    orders = [
        row
        for row in record_repo.list(session, business.id, "orders", limit=50)
        if str((row.data_json or {}).get("order_no") or "").startswith("ORD-")
    ]
    assert len(orders) == 1
    order = orders[0]
    assert order.status == "pending_approval"
    assert (order.data_json or {})["customer_name"] == "Demo Customer"
    approvals = session.exec(select(Approval).where(Approval.status == "pending")).all()
    assert len(approvals) == 1
    payload = approvals[0].payload_json
    assert payload["order"]["order_id"] == order.id
    assert payload["order"]["customer_name"] == "Demo Customer"
    assert payload["order"]["order_module_key"] == "orders"
    assert payload["order"]["receipts_module_key"] == "receipts"
    assert payload["order"]["items"][0]["sku"] == "BULK-1"
    assert payload["order"]["items"][0]["qty"] == 100
    assert payload["deltas"] == [
        {"sku": "BULK-1", "name": "Bulk Rice 5kg", "delta": -100, "unit": "bag"}
    ]


def test_the_approved_order_takes_the_stock_and_writes_the_receipt(session: Any) -> None:
    business = build_business(session, "Demo Kiriana", "demo-kiriana-order-approved")
    result = queue_large_order(session, business)
    order_id = result["order_id"]
    approval = session.exec(select(Approval)).one()

    outcome = execute_approval(session, business, approval, "owner")

    assert outcome["status"] == "executed"
    order = record_repo.get(session, business.id, order_id)
    assert order is not None
    assert order.status == "confirmed"
    inventory = [
        row
        for row in record_repo.list(session, business.id, "inventory", limit=50)
        if (row.data_json or {}).get("sku") == "BULK-1"
    ]
    assert len(inventory) == 1
    assert float(inventory[0].data_json["qty"]) == 400.0
    receipts = [
        row
        for row in record_repo.list(session, business.id, "receipts", limit=50)
        if (row.data_json or {}).get("order_no") == (order.data_json or {})["order_no"]
    ]
    assert len(receipts) == 1
    assert receipts[0].data_json["amount"] == 185000
    assert receipts[0].data_json["method"] == "cash"


def test_a_failed_delta_leaves_the_order_waiting(session: Any) -> None:
    business = build_business(session, "Demo Kiriana", "demo-kiriana-order-failed")
    contact, conversation, message = build_chat(session, business)
    context = tool_context(session, business, contact, conversation, message)
    rice = bulk_rice(session, business)
    result = execute_tool(
        "create_order",
        context,
        {"customer_name": "Demo Customer", "items": [{"sku": "BULK-1", "qty": 100}]},
    )
    order_id = result["order_id"]
    approval = session.exec(select(Approval)).one()
    session.delete(rice)
    session.commit()

    outcome = execute_approval(session, business, approval, "owner")

    assert outcome["status"] == "error"
    assert "no inventory item" in outcome["error"]
    order = record_repo.get(session, business.id, order_id)
    assert order is not None
    assert order.status == "pending_approval"
    receipts = [
        row
        for row in record_repo.list(session, business.id, "receipts", limit=50)
        if (row.data_json or {}).get("order_no") == (order.data_json or {})["order_no"]
    ]
    assert receipts == []


def test_a_failed_delta_rolls_back_the_stock_it_already_applied(session: Any) -> None:
    business = build_business(session, "Demo Kiriana", "demo-kiriana-order-rollback")
    rice = record_repo.create(
        session,
        business_id=business.id,
        module_key="inventory",
        title="Basmati Rice 5kg (demo item)",
        status="in_stock",
        data_json={"sku": "KIR-1001", "name": "Basmati Rice 5kg (demo item)", "qty": 20},
    )
    approval = approval_repo.create(
        session,
        business_id=business.id,
        kind="stock_adjustment",
        title="Large order needs approval: Demo Customer",
        summary="Order for Demo Customer takes 5 Bulk Rice 5kg",
        payload_json={
            "module": "inventory",
            "deltas": [
                {"sku": "KIR-1001", "delta": -5},
                {"sku": "MISSING-1", "delta": -5},
            ],
        },
    )

    outcome = execute_approval(session, business, approval, "owner")

    assert outcome["status"] == "error"
    stored = record_repo.get(session, business.id, rice.id)
    assert stored is not None
    assert float(stored.data_json["qty"]) == 20.0


def test_rejecting_the_order_approval_cancels_the_order(client: Any, session: Any) -> None:
    onboard(client)
    tenant = business_id(client)
    order = record_repo.create(
        session,
        business_id=tenant,
        module_key="orders",
        title="Demo Customer - ORD-1-0003",
        status="pending_approval",
        data_json={
            "order_no": "ORD-1-0003",
            "customer_name": "Demo Customer",
            "items": [],
            "total": 0,
        },
    )
    approval = approval_repo.create(
        session,
        business_id=tenant,
        kind="stock_adjustment",
        title="Large order needs approval: Demo Customer",
        summary="Order for Demo Customer takes 100 Bulk Rice 5kg",
        payload_json={
            "module": "inventory",
            "deltas": [{"sku": "BULK-1", "delta": -100}],
            "order": {
                "order_id": order.id,
                "order_no": "ORD-1-0003",
                "receipt_no": "RCP-ORD-1-0003",
                "customer_name": "Demo Customer",
                "order_module_key": "orders",
                "receipts_module_key": "receipts",
                "total": 185000,
                "payment_method": "cash",
                "placed_at": "2026-12-12",
                "items": [],
            },
        },
    )

    response = client.post(
        f"/api/v1/approvals/{approval.id}/decide",
        json={"decision": "reject", "note": "not today"},
    )

    assert response.status_code == 200, response.text
    session.expire_all()
    stored = record_repo.get(session, tenant, order.id)
    assert stored is not None
    assert stored.status == "cancelled"
