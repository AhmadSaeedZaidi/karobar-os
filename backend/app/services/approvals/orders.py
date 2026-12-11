from __future__ import annotations

from typing import Any

from sqlmodel import Session

from app.db.repositories import module_repo, record_repo
from app.models import Business
from app.services.approvals.errors import ApprovalFailure

ORDER_STATUS_PENDING = "pending_approval"
ORDER_STATUS_CONFIRMED = "confirmed"
ORDER_STATUS_CANCELLED = "cancelled"
ORDER_PAYLOAD_KEY = "order"


def as_int(value: Any) -> int:
    if value is None or isinstance(value, bool):
        return 0
    try:
        return int(float(value))
    except (TypeError, ValueError):
        return 0


def order_info(
    order_id: int,
    order_no: str,
    receipt_no: str,
    customer_name: str,
    order_module_key: str,
    receipts_module_key: str,
    total: float | None,
    payment_method: str,
    placed_at: str,
    items: list[dict[str, Any]],
    note: str = "",
) -> dict[str, Any]:
    return {
        "order_id": order_id,
        "order_no": order_no,
        "receipt_no": receipt_no,
        "customer_name": customer_name,
        "order_module_key": order_module_key,
        "receipts_module_key": receipts_module_key,
        "total": total,
        "payment_method": payment_method,
        "placed_at": placed_at,
        "items": items,
        "note": note,
    }


def order_from_payload(payload: Any) -> dict[str, Any]:
    if not isinstance(payload, dict):
        return {}
    value = payload.get(ORDER_PAYLOAD_KEY)
    return value if isinstance(value, dict) else {}


def complete_order(session: Session, business: Business, info: dict[str, Any]) -> dict[str, Any]:
    order_id = as_int(info.get("order_id"))
    if order_id <= 0:
        raise ApprovalFailure("the approval payload does not name the order to confirm")
    record = record_repo.get(session, business.id, order_id)
    if record is None:
        raise ApprovalFailure(f"the order {order_id} was not found for this business")
    data = dict(record.data_json or {})
    data["approval_status"] = "approved"
    record_repo.update(
        session,
        record,
        commit=False,
        status=ORDER_STATUS_CONFIRMED,
        data_json=data,
    )
    receipt_no = str(info.get("receipt_no") or "").strip()
    receipts_module_key = str(info.get("receipts_module_key") or "").strip()
    if receipt_no and receipts_module_key:
        module = module_repo.get(session, business.id, receipts_module_key)
        if module is None:
            raise ApprovalFailure(f"the receipts module '{receipts_module_key}' was not found")
        record_repo.create(
            session,
            commit=False,
            business_id=business.id,
            module_key=module.key,
            title=receipt_no,
            status=ORDER_STATUS_CONFIRMED,
            data_json={
                "receipt_no": receipt_no,
                "order_no": str(info.get("order_no") or ""),
                "amount": info.get("total"),
                "method": str(info.get("payment_method") or "cash"),
                "issued_at": str(info.get("placed_at") or ""),
            },
        )
    return {"order_id": order_id, "receipt_no": receipt_no}


def cancel_order(session: Session, business: Business, info: dict[str, Any]) -> bool:
    order_id = as_int(info.get("order_id"))
    if order_id <= 0:
        return False
    record = record_repo.get(session, business.id, order_id)
    if record is None:
        return False
    data = dict(record.data_json or {})
    data["approval_status"] = "rejected"
    record_repo.update(
        session,
        record,
        commit=True,
        status=ORDER_STATUS_CANCELLED,
        data_json=data,
    )
    return True
