from __future__ import annotations

from sqlmodel import select

from app.db.repositories import record_repo
from app.models import Approval, Event, Message
from app.services.agent.tools import execute_tool
from app.services.agent.tools.approvals import APPROVAL_KINDS
from app.services.approvals.executor import execute_approval
from app.services.approvals.registry import registered_kinds
from tests.test_agent_support import build_business, build_chat, tool_context


def inventory_qty(session, business, title: str) -> int:
    record = record_repo.list(session, business.id, "inventory", limit=200)
    for item in record:
        if item.title == title:
            return int((item.data_json or {}).get("qty") or 0)
    raise AssertionError(f"inventory record {title} not found")


def test_create_order_refuses_when_the_stock_is_short(session) -> None:
    business = build_business(session, "Demo Kiriana", "demo-kiriana-short")
    contact, conversation, message = build_chat(session, business)
    context = tool_context(session, business, contact, conversation, message)

    result = execute_tool(
        "create_order",
        context,
        {
            "customer_name": "Demo Customer",
            "items": [{"sku": "KIR-1001", "qty": 40}],
        },
    )

    assert "error" in result
    assert result["available"] == 24
    assert result["requested"] == 40
    assert inventory_qty(session, business, "Basmati Rice 5kg (demo item)") == 24
    orders = record_repo.list(session, business.id, "orders", limit=50)
    assert len(orders) == 2


def test_create_order_reduces_stock_and_writes_a_receipt(session) -> None:
    business = build_business(session, "Demo Kiriana", "demo-kiriana-order")
    contact, conversation, message = build_chat(session, business)
    context = tool_context(session, business, contact, conversation, message)

    result = execute_tool(
        "create_order",
        context,
        {
            "customer_name": "Demo Customer",
            "items": [{"sku": "KIR-1001", "qty": 2}, {"name": "white sugar", "qty": 3}],
            "payment_method": "cash",
        },
    )

    assert result["status"] == "created"
    assert result["total"] == 4150
    assert "RECEIPT" in result["receipt"]
    assert inventory_qty(session, business, "Basmati Rice 5kg (demo item)") == 22
    assert inventory_qty(session, business, "White Sugar 1kg (demo item)") == 37

    orders = record_repo.list(session, business.id, "orders", limit=50)
    written = [record for record in orders if (record.data_json or {}).get("order_no") == result["order_no"]]
    assert len(written) == 1

    receipts = record_repo.list(session, business.id, "receipts", limit=50)
    receipt = [record for record in receipts if (record.data_json or {}).get("receipt_no") == result["receipt_no"]]
    assert len(receipt) == 1
    assert receipt[0].data_json["amount"] == 4150


def test_adjust_stock_queues_an_approval_for_a_large_change(session) -> None:
    business = build_business(session, "Demo Kiriana", "demo-kiriana-large")
    contact, conversation, message = build_chat(session, business)
    context = tool_context(session, business, contact, conversation, message)

    result = execute_tool(
        "adjust_stock",
        context,
        {"sku": "KIR-1001", "delta": 80, "reason": "supplier delivery"},
    )

    assert result["status"] == "pending_approval"
    assert inventory_qty(session, business, "Basmati Rice 5kg (demo item)") == 24
    approvals = session.exec(select(Approval).where(Approval.status == "pending")).all()
    assert len(approvals) == 1
    assert approvals[0].kind == "stock_adjustment"
    assert approvals[0].payload_json["delta"] == 80


def test_adjust_stock_applies_a_small_change(session) -> None:
    business = build_business(session, "Demo Kiriana", "demo-kiriana-small")
    contact, conversation, message = build_chat(session, business)
    context = tool_context(session, business, contact, conversation, message)

    result = execute_tool(
        "adjust_stock",
        context,
        {"sku": "KIR-1001", "delta": -3, "reason": "spoiled bags"},
    )

    assert result["status"] == "applied"
    assert result["qty"] == 21
    assert inventory_qty(session, business, "Basmati Rice 5kg (demo item)") == 21
    approvals = session.exec(select(Approval)).all()
    assert approvals == []


def test_adjust_stock_queues_an_approval_for_an_unknown_sku(session) -> None:
    business = build_business(session, "Demo Kiriana", "demo-kiriana-new-sku")
    contact, conversation, message = build_chat(session, business)
    context = tool_context(session, business, contact, conversation, message)

    result = execute_tool(
        "adjust_stock",
        context,
        {"sku": "NEW-9999", "delta": 5, "reason": "counted on the shelf"},
    )

    assert result["status"] == "pending_approval"
    approvals = session.exec(select(Approval).where(Approval.status == "pending")).all()
    assert len(approvals) == 1
    assert approvals[0].payload_json["new_item"] is True


def test_send_whatsapp_queues_an_approval_and_never_sends(session) -> None:
    business = build_business(session, "Demo Kiriana", "demo-kiriana-outbound")
    contact, conversation, message = build_chat(session, business)
    context = tool_context(session, business, contact, conversation, message)

    result = execute_tool(
        "send_whatsapp",
        context,
        {"to_phone": "0000000001", "text": "Your order is ready for pickup."},
    )

    assert result["sent"] is False
    assert result["status"] == "pending"
    approvals = session.exec(select(Approval).where(Approval.kind == "outbound_message")).all()
    assert len(approvals) == 1
    assert approvals[0].status == "pending"
    assert approvals[0].payload_json["text"] == "Your order is ready for pickup."
    outbound = session.exec(select(Message).where(Message.direction == "outbound")).all()
    assert outbound == []


def test_request_approval_creates_a_pending_approval_and_an_event(session) -> None:
    business = build_business(session, "Demo Kiriana", "demo-kiriana-approval")
    contact, conversation, message = build_chat(session, business)
    context = tool_context(session, business, contact, conversation, message)

    result = execute_tool(
        "request_approval",
        context,
        {
            "kind": "custom",
            "title": "Buy 24 bottles of cooking oil",
            "summary": "Restock the cooking oil shelf from the usual supplier.",
            "payload": {"sku": "KIR-1002", "qty": 24},
        },
    )

    assert result["status"] == "pending"
    approvals = session.exec(select(Approval)).all()
    assert len(approvals) == 1
    assert approvals[0].kind == "custom"
    assert approvals[0].payload_json == {"sku": "KIR-1002", "qty": 24}
    kinds = [event.kind for event in session.exec(select(Event)).all()]
    assert "agent.approval_requested" in kinds


def test_request_approval_rejects_a_kind_that_no_executor_runs(session) -> None:
    business = build_business(session, "Demo Kiriana", "demo-kiriana-bad-kind")
    contact, conversation, message = build_chat(session, business)
    context = tool_context(session, business, contact, conversation, message)

    result = execute_tool(
        "request_approval",
        context,
        {
            "kind": "supplier_purchase",
            "title": "Buy 24 bottles of cooking oil",
            "summary": "Restock the cooking oil shelf from the usual supplier.",
        },
    )

    assert "error" in result
    assert session.exec(select(Approval)).all() == []


def test_the_payload_of_a_record_change_approval_is_executed_by_the_owner(session) -> None:
    business = build_business(session, "Demo Kiriana", "demo-kiriana-record-change")
    contact, conversation, message = build_chat(session, business)
    context = tool_context(session, business, contact, conversation, message)

    result = execute_tool(
        "request_approval",
        context,
        {
            "kind": "record_change",
            "title": "Raise a reorder for cooking oil",
            "summary": "Ask the supplier for 24 bottles of cooking oil.",
            "payload": {
                "module_key": "supplier_reorders",
                "action": "create",
                "title": "Metro Wholesale (demo supplier)",
                "status": "draft",
                "data": {
                    "supplier": "Metro Wholesale (demo supplier)",
                    "item": "Cooking Oil 3L (demo item)",
                    "qty": 24,
                },
            },
        },
    )

    assert result["status"] == "pending"
    approval = session.exec(select(Approval)).one()
    assert approval.payload_json["action"] == "create"

    outcome = execute_approval(session, business, approval)

    assert outcome.get("status") != "error"
    rows = record_repo.list(session, business.id, "supplier_reorders", limit=50)
    assert any((row.data_json or {}).get("qty") == 24 for row in rows)


def test_request_approval_kinds_are_the_kinds_an_executor_runs(session) -> None:
    assert set(APPROVAL_KINDS) == set(registered_kinds())


def test_send_whatsapp_queues_the_whole_message_as_the_summary(session) -> None:
    business = build_business(session, "Demo Kiriana", "demo-kiriana-long-message")
    contact, conversation, message = build_chat(session, business)
    context = tool_context(session, business, contact, conversation, message)
    text = ("Your order is ready for pickup. " * 40).strip()

    result = execute_tool(
        "send_whatsapp",
        context,
        {"to_phone": "0000000001", "text": text},
    )

    assert result["sent"] is False
    assert len(text) > 500
    approvals = session.exec(select(Approval).where(Approval.kind == "outbound_message")).all()
    assert len(approvals) == 1
    assert approvals[0].summary == text
    assert approvals[0].payload_json["text"] == text


def test_tool_reads_never_cross_the_tenant_boundary(session) -> None:
    first = build_business(session, "Demo Kiriana", "demo-kiriana-first")
    second = build_business(session, "Other Kiriana", "demo-kiriana-second")
    contact, conversation, message = build_chat(session, first)
    other_contact, other_conversation, other_message = build_chat(session, second, wa_id="0000000002")
    secret = record_repo.create(
        session,
        business_id=second.id,
        module_key="inventory",
        title="Secret Mango Juice (other tenant)",
        status="in_stock",
        data_json={"sku": "OTH-1", "name": "Secret Mango Juice", "qty": 7, "unit": "bottle", "price": 300},
    )
    context = tool_context(session, first, contact, conversation, message)

    listed = execute_tool("list_records", context, {"module": "inventory", "limit": 50})
    assert listed["count"] == 3
    titles = [record["title"] for record in listed["records"]]
    assert "Secret Mango Juice (other tenant)" not in titles

    fetched = execute_tool("get_record", context, {"module": "inventory", "record_id": secret.id})
    assert "error" in fetched

    other_listed = execute_tool(
        "list_records",
        tool_context(session, second, other_contact, other_conversation, other_message),
        {"module": "inventory", "limit": 50},
    )
    assert other_listed["count"] == 4


def test_handover_marks_the_conversation_for_a_person(session) -> None:
    business = build_business(session, "Demo Kiriana", "demo-kiriana-handover")
    contact, conversation, message = build_chat(session, business)
    context = tool_context(session, business, contact, conversation, message)

    result = execute_tool("handover_to_human", context, {"reason": "customer asked for the owner"})

    assert result["status"] == "handover"
    session.refresh(conversation)
    assert conversation.status == "handover"


def test_unknown_tool_and_bad_input_return_an_error(session) -> None:
    business = build_business(session, "Demo Kiriana", "demo-kiriana-bad-input")
    contact, conversation, message = build_chat(session, business)
    context = tool_context(session, business, contact, conversation, message)

    unknown = execute_tool("drop_database", context, {})
    assert "error" in unknown

    bad_order = execute_tool("create_order", context, {"customer_name": "Demo", "items": []})
    assert "error" in bad_order

    bad_module = execute_tool("list_records", context, {"module": "not_a_module"})
    assert "error" in bad_module


def bulk_inventory(session, business, sku: str = "BULK-1", title: str = "Bulk Rice 5kg", qty: int = 500):
    return record_repo.create(
        session,
        business_id=business.id,
        module_key="inventory",
        title=title,
        status="in_stock",
        data_json={
            "sku": sku,
            "name": title,
            "qty": qty,
            "unit": "bag",
            "price": 1850,
            "reorder_level": 10,
        },
    )


def test_create_order_queues_an_approval_for_a_large_order(session) -> None:
    business = build_business(session, "Demo Kiriana", "demo-kiriana-large-order")
    contact, conversation, message = build_chat(session, business)
    context = tool_context(session, business, contact, conversation, message)
    bulk_inventory(session, business)

    result = execute_tool(
        "create_order",
        context,
        {"customer_name": "Demo Customer", "items": [{"sku": "BULK-1", "qty": 100}]},
    )

    assert result["status"] == "pending_approval"
    assert result["threshold"] == 25
    approvals = session.exec(select(Approval).where(Approval.status == "pending")).all()
    assert len(approvals) == 1
    assert approvals[0].kind == "stock_adjustment"
    assert approvals[0].payload_json["module"] == "inventory"
    assert approvals[0].payload_json["deltas"] == [
        {"sku": "BULK-1", "name": "Bulk Rice 5kg", "delta": -100, "unit": "bag"}
    ]
    assert inventory_qty(session, business, "Bulk Rice 5kg") == 500
    orders = record_repo.list(session, business.id, "orders", limit=50)
    assert len(orders) == 3
    pending = [row for row in orders if row.status == "pending_approval"]
    assert len(pending) == 1


def test_create_order_merges_duplicate_lines_of_the_same_item(session) -> None:
    business = build_business(session, "Demo Kiriana", "demo-kiriana-duplicate-lines")
    contact, conversation, message = build_chat(session, business)
    context = tool_context(session, business, contact, conversation, message)
    bulk_inventory(session, business)

    result = execute_tool(
        "create_order",
        context,
        {
            "customer_name": "Demo Customer",
            "items": [{"sku": "BULK-1", "qty": 10}, {"sku": "BULK-1", "qty": 10}],
        },
    )

    assert result["status"] == "created"
    assert len(result["items"]) == 1
    assert result["items"][0]["qty"] == 20
    assert inventory_qty(session, business, "Bulk Rice 5kg") == 480


def test_create_order_writes_nothing_when_the_stock_update_fails(session, monkeypatch) -> None:
    business = build_business(session, "Demo Kiriana", "demo-kiriana-order-rollback")
    contact, conversation, message = build_chat(session, business)
    context = tool_context(session, business, contact, conversation, message)

    def broken_update(*args, **kwargs):
        raise RuntimeError("the stock write failed")

    monkeypatch.setattr(record_repo, "update", broken_update)

    result = execute_tool(
        "create_order",
        context,
        {"customer_name": "Demo Customer", "items": [{"sku": "KIR-1001", "qty": 2}]},
    )

    assert "error" in result
    assert len(record_repo.list(session, business.id, "orders", limit=50)) == 2
    assert len(record_repo.list(session, business.id, "receipts", limit=50)) == 1
    assert inventory_qty(session, business, "Basmati Rice 5kg (demo item)") == 24


def test_create_order_numbers_do_not_collide_past_two_hundred_orders(session) -> None:
    business = build_business(session, "Demo Kiriana", "demo-kiriana-order-number")
    contact, conversation, message = build_chat(session, business)
    context = tool_context(session, business, contact, conversation, message)
    used: set[str] = set()
    for index in range(201):
        number = f"ORD-{business.id}-{index + 1:04d}"
        used.add(number)
        record_repo.create(
            session,
            commit=False,
            business_id=business.id,
            module_key="orders",
            title=f"Bulk order {index}",
            status="new",
            data_json={
                "order_no": number,
                "customer_name": "Bulk customer",
                "items": [],
                "total": 0,
            },
        )
    session.commit()

    result = execute_tool(
        "create_order",
        context,
        {"customer_name": "Demo Customer", "items": [{"sku": "KIR-1001", "qty": 2}]},
    )

    assert result["status"] == "created"
    assert result["order_no"] not in used
    assert int(result["order_no"].rsplit("-", 1)[1]) > 201


def test_create_order_finds_inventory_beyond_the_first_two_hundred_records(session) -> None:
    business = build_business(session, "Demo Kiriana", "demo-kiriana-old-inventory")
    contact, conversation, message = build_chat(session, business)
    context = tool_context(session, business, contact, conversation, message)
    oldest = record_repo.create(
        session,
        business_id=business.id,
        module_key="inventory",
        title="Oldest Rice 5kg",
        status="in_stock",
        data_json={"sku": "OLD-1", "name": "Oldest Rice 5kg", "qty": 500, "unit": "bag", "price": 1850},
    )
    for index in range(200):
        record_repo.create(
            session,
            commit=False,
            business_id=business.id,
            module_key="inventory",
            title=f"Filler {index}",
            status="in_stock",
            data_json={"sku": f"FILL-{index}", "name": f"Filler {index}", "qty": 10, "unit": "bag", "price": 100},
        )
    session.commit()

    result = execute_tool(
        "create_order",
        context,
        {"customer_name": "Demo Customer", "items": [{"sku": "OLD-1", "qty": 2}]},
    )

    assert result["status"] == "created"
    stored = record_repo.get(session, business.id, oldest.id)
    assert int((stored.data_json or {})["qty"]) == 498


def test_create_record_queues_an_approval_for_a_large_qty(session) -> None:
    business = build_business(session, "Demo Kiriana", "demo-kiriana-create-qty")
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
    approvals = session.exec(select(Approval).where(Approval.status == "pending")).all()
    assert len(approvals) == 1
    assert approvals[0].kind == "stock_adjustment"
    assert approvals[0].payload_json["delta"] == 100
    assert approvals[0].payload_json["module"] == "inventory"
    rows = [
        row
        for row in record_repo.list(session, business.id, "inventory", limit=50)
        if row.title == "New Cooking Oil 3L"
    ]
    assert rows == []


def test_update_record_queues_an_approval_for_a_large_qty_change(session) -> None:
    business = build_business(session, "Demo Kiriana", "demo-kiriana-update-qty")
    contact, conversation, message = build_chat(session, business)
    context = tool_context(session, business, contact, conversation, message)
    rice = next(
        row
        for row in record_repo.list(session, business.id, "inventory", limit=50)
        if row.title == "Basmati Rice 5kg (demo item)"
    )

    result = execute_tool(
        "update_record",
        context,
        {"module": "inventory", "record_id": rice.id, "data": {"qty": 100}},
    )

    assert result["status"] == "pending_approval"
    approvals = session.exec(select(Approval).where(Approval.status == "pending")).all()
    assert len(approvals) == 1
    assert approvals[0].kind == "stock_adjustment"
    assert approvals[0].payload_json["delta"] == 76
    stored = record_repo.get(session, business.id, rice.id)
    assert int((stored.data_json or {})["qty"]) == 24

    small = execute_tool(
        "update_record",
        context,
        {"module": "inventory", "record_id": rice.id, "data": {"qty": 26}},
    )

    assert small["record"]["data"]["qty"] == 26


def test_adjust_stock_refuses_an_ambiguous_item_name(session) -> None:
    business = build_business(session, "Demo Kiriana", "demo-kiriana-ambiguous")
    contact, conversation, message = build_chat(session, business)
    context = tool_context(session, business, contact, conversation, message)
    record_repo.create(
        session,
        business_id=business.id,
        module_key="inventory",
        title="Basmati Rice 5kg",
        status="in_stock",
        data_json={"sku": "AMB-1", "name": "Basmati Rice 5kg", "qty": 20, "unit": "bag"},
    )
    record_repo.create(
        session,
        business_id=business.id,
        module_key="inventory",
        title="Brown Rice 5kg",
        status="in_stock",
        data_json={"sku": "AMB-2", "name": "Brown Rice 5kg", "qty": 30, "unit": "bag"},
    )

    result = execute_tool(
        "adjust_stock",
        context,
        {"sku": "Rice 5kg", "delta": -5, "reason": "spoiled bags"},
    )

    assert result["status"] == "pending_approval"
    assert inventory_qty(session, business, "Basmati Rice 5kg") == 20
    assert inventory_qty(session, business, "Brown Rice 5kg") == 30


def test_a_queued_stock_approval_carries_the_exact_item_key(session) -> None:
    business = build_business(session, "Demo Kiriana", "demo-kiriana-exact-key")
    contact, conversation, message = build_chat(session, business)
    context = tool_context(session, business, contact, conversation, message)

    result = execute_tool(
        "adjust_stock",
        context,
        {"sku": "white sugar", "delta": 80, "reason": "supplier delivery"},
    )

    assert result["status"] == "pending_approval"
    approval = session.exec(select(Approval)).one()
    assert approval.payload_json["sku"] == "KIR-1003"

    outcome = execute_approval(session, business, approval, "owner")

    assert outcome["status"] == "executed"
    assert inventory_qty(session, business, "White Sugar 1kg (demo item)") == 120
