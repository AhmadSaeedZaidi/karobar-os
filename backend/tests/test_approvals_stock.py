from __future__ import annotations

from typing import Any

from sqlmodel import select

from app.db.repositories import approval_repo, record_repo
from app.models import Approval
from app.services.agent.tools import execute_tool
from app.services.approvals.executor import execute_approval
from tests.test_agent_support import build_business, build_chat, tool_context


def test_an_approved_new_stock_item_is_created(session: Any) -> None:
    business = build_business(session, "Demo Kiriana", "demo-kiriana-new-item")
    contact, conversation, message = build_chat(session, business)
    context = tool_context(session, business, contact, conversation, message)

    result = execute_tool(
        "adjust_stock",
        context,
        {
            "sku": "NEW-9999",
            "delta": 5,
            "reason": "counted on the shelf",
            "unit": "jar",
            "price": 250,
        },
    )

    assert result["status"] == "pending_approval"
    approval = session.exec(select(Approval)).one()
    assert approval.payload_json["new_item"] is True
    assert approval.payload_json["deltas"][0]["unit"] == "jar"
    assert approval.payload_json["deltas"][0]["rate"] == 250

    outcome = execute_approval(session, business, approval, "owner")

    assert outcome["status"] == "executed"
    items = [
        row
        for row in record_repo.list(session, business.id, "inventory", limit=50)
        if (row.data_json or {}).get("sku") == "NEW-9999"
    ]
    assert len(items) == 1
    assert items[0].title == "NEW-9999"
    assert items[0].data_json["qty"] == 5
    assert items[0].data_json["unit"] == "jar"
    assert items[0].data_json["price"] == 250


def test_an_approved_new_inventory_record_is_created(session: Any) -> None:
    business = build_business(session, "Demo Kiriana", "demo-kiriana-new-record")
    contact, conversation, message = build_chat(session, business)
    context = tool_context(session, business, contact, conversation, message)

    result = execute_tool(
        "create_record",
        context,
        {
            "module": "inventory",
            "title": "New Cooking Oil 3L",
            "data": {
                "sku": "KIR-2002",
                "name": "New Cooking Oil 3L",
                "qty": 100,
                "unit": "bottle",
                "price": 1120,
            },
        },
    )

    assert result["status"] == "pending_approval"
    approval = session.exec(select(Approval)).one()
    assert approval.payload_json["new_item"] is True

    outcome = execute_approval(session, business, approval, "owner")

    assert outcome["status"] == "executed"
    items = [
        row
        for row in record_repo.list(session, business.id, "inventory", limit=50)
        if (row.data_json or {}).get("sku") == "KIR-2002"
    ]
    assert len(items) == 1
    assert items[0].data_json["name"] == "New Cooking Oil 3L"
    assert items[0].data_json["qty"] == 100
    assert items[0].data_json["unit"] == "bottle"
    assert items[0].data_json["price"] == 1120


def test_a_stock_approval_without_the_new_item_flag_still_fails(session: Any) -> None:
    business = build_business(session, "Demo Kiriana", "demo-kiriana-no-new-item")
    approval = approval_repo.create(
        session,
        business_id=business.id,
        kind="stock_adjustment",
        title="Large stock change needs approval",
        summary="Stock change of 5 for GHEE-1",
        payload_json={"module": "inventory", "deltas": [{"sku": "GHEE-1", "delta": 5}]},
    )

    outcome = execute_approval(session, business, approval, "owner")

    assert outcome["status"] == "error"
    assert "no inventory item" in outcome["error"]
    created = [
        row
        for row in record_repo.list(session, business.id, "inventory", limit=50)
        if (row.data_json or {}).get("sku") == "GHEE-1"
    ]
    assert created == []
