from __future__ import annotations

from typing import Any

from sqlmodel import Session

from app.core.config import get_settings
from app.db.repositories import approval_repo, record_repo
from app.models import Approval, Business
from app.services.agent.tools.base import ToolContext
from app.services.agent.tools.common import (
    as_int,
    as_number,
    find_item_record,
    has_field,
    inventory_module,
    item_record_key,
)
from app.services.events import emit

ADJUST_STOCK_SCHEMA = {
    "type": "object",
    "properties": {
        "sku": {"type": "string", "description": "SKU of the item to adjust."},
        "delta": {"type": "number", "description": "Signed change in quantity, negative removes stock."},
        "reason": {"type": "string", "description": "Why the stock is changing."},
        "unit": {"type": "string", "description": "Unit of the item, only for a SKU that is not in stock yet."},
        "price": {"type": "number", "description": "Price of one unit, only for a SKU that is not in stock yet."},
    },
    "required": ["sku", "delta", "reason"],
}


def stock_approval_payload(
    module_key: str,
    reason: str,
    threshold: int,
    deltas: list[dict[str, Any]],
) -> dict[str, Any]:
    payload: dict[str, Any] = {
        "module": module_key,
        "reason": reason,
        "threshold": threshold,
        "deltas": deltas,
    }
    if len(deltas) == 1:
        key = str(deltas[0].get("sku") or deltas[0].get("item") or deltas[0].get("name") or "").strip()
        if key:
            payload["sku"] = key
            payload["delta"] = deltas[0].get("delta")
    return payload


def queue_stock_approval(
    session: Session,
    business: Business,
    *,
    title: str,
    summary: str,
    reason: str,
    module_key: str,
    deltas: list[dict[str, Any]],
    threshold: int,
    flags: dict[str, Any] | None = None,
) -> Approval:
    payload = stock_approval_payload(module_key, reason, threshold, deltas)
    if flags:
        payload.update(flags)
    approval = approval_repo.create(
        session,
        business_id=business.id,
        kind="stock_adjustment",
        title=title,
        summary=summary,
        payload_json=payload,
        status="pending",
    )
    event_payload: dict[str, Any] = {"approval_id": approval.id, "kind": "stock_adjustment"}
    if flags:
        event_payload.update(flags)
    emit(
        session,
        business.id,
        "agent.approval_requested",
        "agent",
        title,
        summary,
        event_payload,
    )
    return approval


def adjust_stock(context: ToolContext, arguments: dict[str, Any]) -> dict[str, Any]:
    session = context.session
    business = context.business
    sku = str(arguments.get("sku") or "").strip()
    reason = str(arguments.get("reason") or "").strip()
    raw_delta = arguments.get("delta")
    delta = as_int(raw_delta, 0)
    if isinstance(raw_delta, bool) or not isinstance(raw_delta, (int, float, str)):
        return {"error": "delta must be a number"}
    if not sku:
        return {"error": "sku is required"}
    if delta == 0:
        return {"error": "delta must not be zero"}
    module = inventory_module(session, business.id)
    if module is None:
        return {"error": "this business has no inventory module"}
    threshold = get_settings().approval_stock_threshold
    record = find_item_record(session, business.id, module.key, sku, sku)
    unit = str(arguments.get("unit") or "").strip()
    rate = as_number(arguments.get("price"))
    if record is None:
        new_item: dict[str, Any] = {"sku": sku, "delta": delta}
        if unit:
            new_item["unit"] = unit
        if rate is not None:
            new_item["rate"] = rate
        approval = queue_stock_approval(
            session,
            business,
            title=f"New stock item needs approval: {sku}",
            summary=f"{reason or 'Stock adjustment'} for a SKU that is not in the inventory yet.",
            reason=reason or f"Stock adjustment for {sku}",
            module_key=module.key,
            deltas=[new_item],
            threshold=threshold,
            flags={"new_item": True},
        )
        return {
            "status": "pending_approval",
            "approval_id": approval.id,
            "sku": sku,
            "delta": delta,
            "reason": "the SKU is not in the inventory yet, so the owner must approve it",
        }
    key = item_record_key(record)
    if abs(delta) > threshold:
        change: dict[str, Any] = {"sku": key, "delta": delta}
        if unit:
            change["unit"] = unit
        if rate is not None:
            change["rate"] = rate
        approval = queue_stock_approval(
            session,
            business,
            title=f"Large stock change needs approval: {key}",
            summary=reason or f"Stock change of {delta} for {key}",
            reason=reason or f"Stock change of {delta} for {key}",
            module_key=module.key,
            deltas=[change],
            threshold=threshold,
        )
        return {
            "status": "pending_approval",
            "approval_id": approval.id,
            "sku": key,
            "item": record.title,
            "delta": delta,
            "threshold": threshold,
            "reason": f"a change of {abs(delta)} is larger than the approval limit of {threshold}",
        }
    current = as_int((record.data_json or {}).get("qty"), 0)
    updated_qty = current + delta
    if updated_qty < 0:
        return {
            "error": f"only {current} of {record.title} are in stock, so {abs(delta)} cannot be removed",
            "available": current,
            "requested": abs(delta),
        }
    data = dict(record.data_json or {})
    data["qty"] = updated_qty
    fields: dict[str, Any] = {"data_json": data}
    if has_field(module, "status"):
        fields["status"] = stock_status(data, updated_qty)
    updated = record_repo.update(session, record, **fields)
    emit(
        session,
        business.id,
        "agent.stock_adjusted",
        "agent",
        f"Stock adjusted for {updated.title}",
        reason or f"{delta:+d}",
        {"record_id": updated.id, "sku": sku, "delta": delta, "qty": updated_qty},
    )
    return {
        "status": "applied",
        "sku": key,
        "item": updated.title,
        "delta": delta,
        "previous_qty": current,
        "qty": updated_qty,
    }


def stock_status(data: dict[str, Any], qty: int) -> str:
    reorder = as_int(data.get("reorder_level"), 0)
    if qty <= 0:
        return "out_of_stock"
    if reorder and qty <= reorder:
        return "low"
    return "in_stock"
