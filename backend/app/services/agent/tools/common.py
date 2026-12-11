from __future__ import annotations

from typing import Any

from sqlalchemy import func
from sqlmodel import Session, select

from app.db.repositories import module_repo
from app.models import Module, Record


def module_for(
    session: Session,
    business_id: int,
    key: str,
    required_fields: set[str],
) -> Module | None:
    module = module_repo.get(session, business_id, key)
    if module is not None:
        return module
    for candidate in module_repo.list_for_business(session, business_id):
        fields = {
            str(field.get("key"))
            for field in candidate.fields_json or []
            if isinstance(field, dict)
        }
        if required_fields <= fields:
            return candidate
    return None


def inventory_module(session: Session, business_id: int) -> Module | None:
    return module_for(session, business_id, "inventory", {"sku", "qty"})


def orders_module(session: Session, business_id: int) -> Module | None:
    return module_for(session, business_id, "orders", {"order_no"})


def receipts_module(session: Session, business_id: int) -> Module | None:
    return module_for(session, business_id, "receipts", {"receipt_no"})


def module_records(session: Session, business_id: int, module_key: str) -> list[Record]:
    statement = select(Record).where(
        Record.business_id == business_id,
        Record.module_key == module_key,
    )
    return list(session.exec(statement).all())


def count_records(session: Session, business_id: int, module_key: str) -> int:
    statement = select(func.count(Record.id)).where(
        Record.business_id == business_id,
        Record.module_key == module_key,
    )
    return int(session.execute(statement).scalar_one())


def find_item_record(
    session: Session,
    business_id: int,
    module_key: str,
    sku: str,
    name: str,
) -> Record | None:
    candidates = module_records(session, business_id, module_key)
    sku_key = (sku or "").strip().casefold()
    name_key = (name or "").strip().casefold()
    if sku_key:
        for record in candidates:
            value = str((record.data_json or {}).get("sku") or "").strip().casefold()
            if value and value == sku_key:
                return record
    if name_key:
        for record in candidates:
            value = str((record.data_json or {}).get("name") or record.title or "").strip().casefold()
            if value and value == name_key:
                return record
        matches = [
            record
            for record in candidates
            if name_key in str((record.data_json or {}).get("name") or record.title or "").strip().casefold()
        ]
        if len(matches) == 1:
            return matches[0]
    return None


def item_record_key(record: Record) -> str:
    data = record.data_json or {}
    return str(data.get("sku") or data.get("name") or record.title or "").strip()


def as_int(value: Any, default: int = 0) -> int:
    if value is None or isinstance(value, bool):
        return default
    try:
        return int(float(value))
    except (TypeError, ValueError):
        return default


def as_number(value: Any, default: float | None = None) -> float | None:
    if value is None or isinstance(value, bool):
        return default
    try:
        return float(value)
    except (TypeError, ValueError):
        return default


def has_field(module: Module, key: str) -> bool:
    return any(
        isinstance(field, dict) and str(field.get("key")) == key
        for field in module.fields_json or []
    )
