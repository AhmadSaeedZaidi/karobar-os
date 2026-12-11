from __future__ import annotations

from datetime import UTC, datetime
from typing import Any

from sqlmodel import Session

from app.core.config import get_settings
from app.db.repositories import record_repo
from app.models import Business, Module
from app.services.agent.tools.base import ToolContext
from app.services.agent.tools.common import (
    as_int,
    as_number,
    count_records,
    find_item_record,
    has_field,
    inventory_module,
    item_record_key,
    orders_module,
    receipts_module,
)
from app.services.agent.tools.stock import queue_stock_approval
from app.services.approvals.orders import ORDER_STATUS_PENDING, order_info
from app.services.events import emit

CREATE_ORDER_SCHEMA = {
    "type": "object",
    "properties": {
        "customer_name": {"type": "string", "description": "Name of the customer placing the order."},
        "items": {
            "type": "array",
            "description": "Lines of the order.",
            "items": {
                "type": "object",
                "properties": {
                    "sku": {"type": "string", "description": "SKU of the item."},
                    "name": {"type": "string", "description": "Name of the item."},
                    "qty": {"type": "number", "description": "How many units to take."},
                },
                "required": ["qty"],
            },
        },
        "notes": {"type": "string", "description": "Note for the order."},
        "payment_method": {"type": "string", "description": "How the customer will pay."},
    },
    "required": ["customer_name", "items"],
}


def create_order(context: ToolContext, arguments: dict[str, Any]) -> dict[str, Any]:
    session = context.session
    business = context.business
    customer_name = str(arguments.get("customer_name") or "").strip()
    notes = str(arguments.get("notes") or "").strip()
    payment_method = str(arguments.get("payment_method") or "").strip() or "cash"
    raw_items = arguments.get("items")
    if not customer_name:
        return {"error": "customer_name is required"}
    if not isinstance(raw_items, list) or not raw_items:
        return {"error": "items must be a non-empty list"}
    inventory = inventory_module(session, business.id)
    if inventory is None:
        return {"error": "this business has no inventory module"}
    orders = orders_module(session, business.id)
    if orders is None:
        return {"error": "this business has no orders module"}
    lines, failure = build_order_lines(session, business.id, inventory.key, raw_items)
    if failure is not None:
        return failure
    threshold = get_settings().approval_stock_threshold
    priced = all(line["price"] is not None for line in lines)
    total = round(sum(float(line["line_total"]) for line in lines), 2) if priced else None
    today = datetime.now(UTC).date().isoformat()
    sequence = count_records(session, business.id, orders.key) + 1
    order_no = f"ORD-{business.id}-{sequence:04d}"
    receipt_no = f"RCP-{order_no}"
    order_data = {
        "order_no": order_no,
        "customer_name": customer_name,
        "items": [
            {
                "name": line["name"],
                "sku": line["sku"],
                "qty": line["qty"],
                "unit": line["unit"],
                "price": line["price"],
                "line_total": line["line_total"],
            }
            for line in lines
        ],
        "total": total,
        "placed_at": today,
        "note": notes,
    }
    receipt_module = receipts_module(session, business.id)
    if any(line["qty"] > threshold for line in lines):
        return queue_order_approval(
            session,
            business,
            inventory,
            lines,
            threshold,
            customer_name,
            orders=orders,
            receipts=receipt_module,
            order_no=order_no,
            receipt_no=receipt_no,
            total=total,
            payment_method=payment_method,
            placed_at=today,
            items=order_data["items"],
            note=notes,
        )
    receipt_recorded = False
    try:
        order = record_repo.create(
            session,
            commit=False,
            business_id=business.id,
            module_key=orders.key,
            title=f"{customer_name} - {order_no}",
            status="new",
            data_json=order_data,
        )
        for line in lines:
            record = record_repo.get(session, business.id, line["record_id"])
            if record is None:
                raise RuntimeError("the inventory changed while the order was being written")
            data = dict(record.data_json or {})
            remaining = as_int(data.get("qty"), 0) - line["qty"]
            data["qty"] = remaining
            fields: dict[str, Any] = {"data_json": data}
            if has_field(inventory, "status"):
                fields["status"] = stock_status(data, remaining)
            record_repo.update(session, record, commit=False, **fields)
            line["remaining"] = remaining
        if receipt_module is not None:
            record_repo.create(
                session,
                commit=False,
                business_id=business.id,
                module_key=receipt_module.key,
                title=receipt_no,
                status="confirmed",
                data_json={
                    "receipt_no": receipt_no,
                    "order_no": order_no,
                    "amount": total,
                    "method": payment_method,
                    "issued_at": today,
                },
            )
            receipt_recorded = True
        session.commit()
    except Exception as exc:
        session.rollback()
        return {"error": f"the order was not created: {exc}"}
    for line in lines:
        emit(
            session,
            business.id,
            "agent.stock_adjusted",
            "agent",
            f"Stock reduced for {line['name']}",
            f"{line['qty']} taken for order {order_no}",
            {
                "record_id": line["record_id"],
                "sku": line["sku"],
                "delta": -line["qty"],
                "qty": line["remaining"],
            },
        )
    emit(
        session,
        business.id,
        "agent.order_created",
        "agent",
        f"Order {order_no} created for {customer_name}",
        f"{len(lines)} item(s), total {total if total is not None else 'not recorded'}",
        {"order_no": order_no, "receipt_no": receipt_no, "order_id": order.id},
    )
    if receipt_recorded:
        emit(
            session,
            business.id,
            "agent.receipt_created",
            "agent",
            f"Receipt {receipt_no} created",
            customer_name,
            {"receipt_no": receipt_no, "order_no": order_no},
        )
    text = receipt_text(
        receipt_no=receipt_no,
        order_no=order_no,
        customer_name=customer_name,
        lines=lines,
        total=total,
        method=payment_method,
        issued_at=today,
    )
    return {
        "status": "created",
        "order_no": order_no,
        "receipt_no": receipt_no,
        "total": total,
        "items": [
            {
                "name": line["name"],
                "sku": line["sku"],
                "qty": line["qty"],
                "unit": line["unit"],
                "price": line["price"],
            }
            for line in lines
        ],
        "receipt": text,
    }


def build_order_lines(
    session: Session,
    business_id: int,
    module_key: str,
    raw_items: list[Any],
) -> tuple[list[dict[str, Any]], dict[str, Any] | None]:
    lines: list[dict[str, Any]] = []
    positions: dict[int, int] = {}
    for raw in raw_items:
        if not isinstance(raw, dict):
            return [], {"error": "each item must be an object"}
        sku = str(raw.get("sku") or "").strip()
        name = str(raw.get("name") or "").strip()
        qty = as_int(raw.get("qty"), 0)
        if qty <= 0:
            label = sku or name or "item"
            return [], {"error": f"quantity for '{label}' must be a positive number"}
        record = find_item_record(session, business_id, module_key, sku, name)
        if record is None:
            label = sku or name or "item"
            return [], {
                "error": f"'{label}' is not in the inventory, so the order was not created",
                "item": label,
            }
        data = record.data_json or {}
        position = positions.get(record.id)
        if position is None:
            positions[record.id] = len(lines)
            lines.append(
                {
                    "record_id": record.id,
                    "key": item_record_key(record),
                    "sku": str(data.get("sku") or sku),
                    "name": str(data.get("name") or record.title),
                    "qty": qty,
                    "unit": str(data.get("unit") or "").strip(),
                    "price": as_number(data.get("price")),
                    "available": 0,
                    "line_total": None,
                    "remaining": 0,
                }
            )
            continue
        lines[position]["qty"] += qty
    for line in lines:
        record = record_repo.get(session, business_id, line["record_id"])
        if record is None:
            return [], {
                "error": "an item of this order is no longer in the inventory, so the order was not created"
            }
        available = as_int((record.data_json or {}).get("qty"), 0)
        line["available"] = available
        if line["qty"] > available:
            return [], {
                "error": (
                    f"only {available} {line['unit']} of {line['name']} are available, "
                    "so the order was not created"
                ).replace("  ", " "),
                "item": line["name"],
                "available": available,
                "requested": line["qty"],
            }
        price = line["price"]
        line["line_total"] = round(price * line["qty"], 2) if price is not None else None
    return lines, None


def queue_order_approval(
    session: Session,
    business: Business,
    inventory: Module,
    lines: list[dict[str, Any]],
    threshold: int,
    customer_name: str,
    *,
    orders: Module | None = None,
    receipts: Module | None = None,
    order_no: str = "",
    receipt_no: str = "",
    total: float | None = None,
    payment_method: str = "cash",
    placed_at: str = "",
    items: list[dict[str, Any]] | None = None,
    note: str = "",
) -> dict[str, Any]:
    parts = [f"{line['qty']} {line['name']}" for line in lines]
    summary = f"Order for {customer_name} takes {', '.join(parts)}"
    deltas = [
        {
            "sku": line["key"],
            "name": line["name"],
            "delta": -line["qty"],
            "unit": line["unit"],
        }
        for line in lines
    ]
    order = None
    if orders is not None:
        order = record_repo.create(
            session,
            commit=True,
            business_id=business.id,
            module_key=orders.key,
            title=f"{customer_name} - {order_no}",
            status=ORDER_STATUS_PENDING,
            data_json={
                "order_no": order_no,
                "customer_name": customer_name,
                "items": items or [],
                "total": total,
                "placed_at": placed_at,
                "note": note,
                "approval_status": ORDER_STATUS_PENDING,
            },
        )
    order_details: dict[str, Any] = {}
    if order is not None and orders is not None:
        order_details = order_info(
            order_id=order.id,
            order_no=order_no,
            receipt_no=receipt_no,
            customer_name=customer_name,
            order_module_key=orders.key,
            receipts_module_key=receipts.key if receipts is not None else "",
            total=total,
            payment_method=payment_method,
            placed_at=placed_at,
            items=items or [],
            note=note,
        )
    approval = queue_stock_approval(
        session,
        business,
        title=f"Large order needs approval: {customer_name}",
        summary=summary,
        reason=summary,
        module_key=inventory.key,
        deltas=deltas,
        threshold=threshold,
        flags={"order": order_details} if order_details else None,
    )
    return {
        "status": "pending_approval",
        "approval_id": approval.id,
        "order_id": order.id if order is not None else None,
        "order_no": order_no,
        "threshold": threshold,
        "reason": (
            f"the order is waiting for the owner's approval because it takes more than {threshold} units"
        ),
        "items": [
            {
                "name": line["name"],
                "sku": line["sku"],
                "qty": line["qty"],
                "unit": line["unit"],
            }
            for line in lines
        ],
    }


def receipt_text(
    receipt_no: str,
    order_no: str,
    customer_name: str,
    lines: list[dict[str, Any]],
    total: float | None,
    method: str,
    issued_at: str,
) -> str:
    parts = [
        f"KAROBAR RECEIPT {receipt_no}",
        f"Order: {order_no}",
        f"Customer: {customer_name}",
        "Items:",
    ]
    for line in lines:
        unit = line["unit"]
        suffix = f" {unit}" if unit else ""
        price = line["price"]
        if price is None:
            parts.append(f"- {line['name']} x{line['qty']}{suffix} (price not recorded)")
        else:
            parts.append(f"- {line['name']} x{line['qty']}{suffix} @ {price:g}")
    parts.append(f"Total: {total:g}" if total is not None else "Total: not available, price not recorded")
    parts.append(f"Payment: {method}")
    parts.append(f"Date: {issued_at}")
    return "\n".join(parts)


def stock_status(data: dict[str, Any], qty: int) -> str:
    reorder = as_int(data.get("reorder_level"), 0)
    if qty <= 0:
        return "out_of_stock"
    if reorder and qty <= reorder:
        return "low"
    return "in_stock"
