from __future__ import annotations

from typing import Any

from sqlmodel import Session

from app.core.config import get_settings
from app.db.repositories import module_repo, record_repo
from app.models import Business, Module
from app.services.agent.tools.base import ToolContext
from app.services.agent.tools.common import as_int, has_field, inventory_module
from app.services.agent.tools.stock import queue_stock_approval
from app.services.events import emit

LIST_RECORDS_SCHEMA = {
    "type": "object",
    "properties": {
        "module": {"type": "string", "description": "Module key, for example inventory or orders."},
        "status": {"type": "string", "description": "Optional status filter."},
        "search": {"type": "string", "description": "Optional text searched in record titles."},
        "limit": {"type": "integer", "description": "How many records to read, at most 50."},
    },
    "required": ["module"],
}

GET_RECORD_SCHEMA = {
    "type": "object",
    "properties": {
        "module": {"type": "string", "description": "Module key the record belongs to."},
        "record_id": {"type": "integer", "description": "Identifier of the record."},
    },
    "required": ["module", "record_id"],
}

CREATE_RECORD_SCHEMA = {
    "type": "object",
    "properties": {
        "module": {"type": "string", "description": "Module key to write into."},
        "title": {"type": "string", "description": "Short title for the record."},
        "data": {"type": "object", "description": "Field values for the record."},
        "status": {"type": "string", "description": "Optional status for the record."},
    },
    "required": ["module", "title", "data"],
}

UPDATE_RECORD_SCHEMA = {
    "type": "object",
    "properties": {
        "module": {"type": "string", "description": "Module key the record belongs to."},
        "record_id": {"type": "integer", "description": "Identifier of the record."},
        "status": {"type": "string", "description": "New status, optional."},
        "data": {"type": "object", "description": "Field values to merge into the record."},
    },
    "required": ["module", "record_id"],
}


def queue_qty_approval(
    session: Session,
    business: Business,
    module: Module,
    key: str,
    change: int,
    threshold: int,
    title: str,
    summary: str,
    extra: dict[str, Any] | None = None,
    new_item: bool = False,
) -> dict[str, Any]:
    delta: dict[str, Any] = {"sku": key, "name": key, "delta": change}
    if extra:
        delta.update(extra)
    approval = queue_stock_approval(
        session,
        business,
        title=title,
        summary=summary,
        reason=summary,
        module_key=module.key,
        deltas=[delta],
        threshold=threshold,
        flags={"new_item": True} if new_item else None,
    )
    return {
        "status": "pending_approval",
        "approval_id": approval.id,
        "threshold": threshold,
        "reason": f"a stock change of {abs(change)} is larger than the approval limit of {threshold}",
    }


def record_payload(record: Any) -> dict[str, Any]:
    return {
        "id": record.id,
        "module": record.module_key,
        "title": record.title,
        "status": record.status,
        "data": record.data_json or {},
    }


def list_records(context: ToolContext, arguments: dict[str, Any]) -> dict[str, Any]:
    session = context.session
    business = context.business
    module_key = str(arguments.get("module") or "").strip()
    if not module_key:
        return {"error": "module is required"}
    module = module_repo.get(session, business.id, module_key)
    if module is None:
        return {"error": f"module '{module_key}' does not exist for this business"}
    status = str(arguments.get("status") or "").strip() or None
    search = str(arguments.get("search") or "").strip() or None
    limit = max(1, min(as_int(arguments.get("limit"), 20), 50))
    records = record_repo.list(session, business.id, module.key, status=status, search=search, limit=limit)
    return {
        "module": module.key,
        "title": module.title,
        "count": len(records),
        "records": [record_payload(record) for record in records],
    }


def get_record(context: ToolContext, arguments: dict[str, Any]) -> dict[str, Any]:
    session = context.session
    business = context.business
    module_key = str(arguments.get("module") or "").strip()
    record_id = as_int(arguments.get("record_id"), 0)
    if record_id <= 0:
        return {"error": "record_id is required"}
    record = record_repo.get(session, business.id, record_id)
    if record is None:
        return {"error": f"record {record_id} was not found for this business"}
    if module_key and record.module_key != module_key:
        return {"error": f"record {record_id} does not belong to module '{module_key}'"}
    return {"record": record_payload(record)}


def create_record(context: ToolContext, arguments: dict[str, Any]) -> dict[str, Any]:
    session = context.session
    business = context.business
    module_key = str(arguments.get("module") or "").strip()
    title = str(arguments.get("title") or "").strip()
    data = arguments.get("data")
    status = str(arguments.get("status") or "").strip() or "new"
    if not module_key:
        return {"error": "module is required"}
    if not title:
        return {"error": "title is required"}
    if not isinstance(data, dict):
        return {"error": "data must be an object"}
    module = module_repo.get(session, business.id, module_key)
    if module is None:
        return {"error": f"module '{module_key}' does not exist for this business"}
    missing = [
        str(field.get("key"))
        for field in module.fields_json or []
        if isinstance(field, dict)
        and field.get("required")
        and str(field.get("key")) not in data
        and str(field.get("key")) != "status"
    ]
    if missing:
        return {"error": f"missing required fields: {', '.join(missing)}"}
    threshold = get_settings().approval_stock_threshold
    if has_field(module, "qty") and "qty" in data:
        change = as_int(data.get("qty"), 0)
        if abs(change) > threshold:
            key = str(data.get("sku") or data.get("name") or title).strip()
            extra: dict[str, Any] = {"title": title}
            name = str(data.get("name") or "").strip()
            if name:
                extra["name"] = name
            if data.get("unit"):
                extra["unit"] = str(data.get("unit"))
            rate = data.get("price")
            if isinstance(rate, (int, float)) and not isinstance(rate, bool):
                extra["rate"] = rate
            inventory = inventory_module(session, business.id)
            return queue_qty_approval(
                session,
                business,
                module=module,
                key=key,
                change=change,
                threshold=threshold,
                title=f"Large stock change needs approval: {key}",
                summary=f"New {module.title} record with {change} in stock",
                extra=extra,
                new_item=inventory is not None and module.key == inventory.key,
            )
    record = record_repo.create(
        session,
        business_id=business.id,
        module_key=module.key,
        title=title,
        status=status,
        data_json=data,
    )
    emit(
        session,
        business.id,
        "agent.record_created",
        "agent",
        f"Record created in {module.title}",
        title,
        {"module": module.key, "record_id": record.id},
    )
    return {"record": record_payload(record)}


def update_record(context: ToolContext, arguments: dict[str, Any]) -> dict[str, Any]:
    session = context.session
    business = context.business
    module_key = str(arguments.get("module") or "").strip()
    record_id = as_int(arguments.get("record_id"), 0)
    if record_id <= 0:
        return {"error": "record_id is required"}
    record = record_repo.get(session, business.id, record_id)
    if record is None:
        return {"error": f"record {record_id} was not found for this business"}
    if module_key and record.module_key != module_key:
        return {"error": f"record {record_id} does not belong to module '{module_key}'"}
    data = arguments.get("data")
    if data is not None and not isinstance(data, dict):
        return {"error": "data must be an object"}
    status = str(arguments.get("status") or "").strip()
    merged = dict(record.data_json or {})
    if data:
        merged.update(data)
    module = module_repo.get(session, business.id, record.module_key)
    threshold = get_settings().approval_stock_threshold
    if module is not None and has_field(module, "qty") and "qty" in merged:
        current = as_int((record.data_json or {}).get("qty"), 0)
        change = as_int(merged.get("qty"), 0) - current
        if abs(change) > threshold:
            existing = record.data_json or {}
            key = str(merged.get("sku") or existing.get("sku") or record.title).strip()
            return queue_qty_approval(
                session,
                business,
                module=module,
                key=key,
                change=change,
                threshold=threshold,
                title=f"Large stock change needs approval: {key}",
                summary=f"Stock change of {change} for {record.title}",
            )
    fields: dict[str, Any] = {"data_json": merged}
    if status:
        fields["status"] = status
    updated = record_repo.update(session, record, **fields)
    emit(
        session,
        business.id,
        "agent.record_updated",
        "agent",
        f"Record updated in {updated.module_key}",
        updated.title,
        {"module": updated.module_key, "record_id": updated.id, "status": updated.status},
    )
    return {"record": record_payload(updated)}
