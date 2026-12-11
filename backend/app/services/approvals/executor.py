from __future__ import annotations

import logging
from typing import Any

from sqlmodel import Session, select

from app.core.crypto import decrypt
from app.db.repositories import (
    channel_repo,
    contact_repo,
    conversation_repo,
    message_repo,
    module_repo,
    record_repo,
)
from app.models import Approval, Business, Message, Record, WhatsappChannel
from app.services.approvals.errors import ApprovalFailure
from app.services.approvals.lifecycle import (
    CONFLICT_ERROR_CODE,
    STALE_EXECUTION_ERROR,
    STATUS_APPROVED,
    STATUS_FAILED,
    claim_approval,
    fail_stale_execution,
    finalize_approval,
    is_stale_execution,
)
from app.services.approvals.orders import complete_order, order_from_payload
from app.services.approvals.registry import (
    ApprovalHandler,
    get_handler,
    register_handler,
    registered_kinds,
)
from app.services.events import emit
from app.services.whatsapp.client import WhatsAppClient

logger = logging.getLogger(__name__)

EVENT_KIND = "approval.executed"
DEFAULT_ACTOR = "owner"
DEFAULT_STOCK_MODULE = "inventory"


def build_client(channel: WhatsappChannel) -> WhatsAppClient:
    return WhatsAppClient(channel.phone_number_id, decrypt(channel.access_token))


def _to_float(value: Any) -> float | None:
    if isinstance(value, bool):
        return None
    if isinstance(value, (int, float)):
        return float(value)
    if isinstance(value, str):
        cleaned = value.strip().replace(",", "")
        if not cleaned:
            return None
        try:
            return float(cleaned)
        except ValueError:
            return None
    return None


def _error(kind: str, message: str) -> dict[str, Any]:
    return {"status": "error", "kind": kind, "error": message}


def _stock_status(qty: float, reorder_level: float) -> str:
    if qty <= 0:
        return "out_of_stock"
    if reorder_level > 0 and qty <= reorder_level:
        return "low"
    return "in_stock"


def _message_id_from_response(response: Any) -> str | None:
    if not isinstance(response, dict):
        return None
    messages = response.get("messages")
    if isinstance(messages, list) and messages:
        first = messages[0]
        if isinstance(first, dict):
            value = first.get("id")
            if value:
                return str(value)
    return None


def _payload(approval: Approval) -> dict[str, Any]:
    payload = approval.payload_json
    return payload if isinstance(payload, dict) else {}


def _rollback(session: Session) -> None:
    try:
        session.rollback()
    except Exception:
        logger.exception("the approval session could not be rolled back")


def _handle_outbound_message(
    session: Session,
    business: Business,
    approval: Approval,
    actor: str,
) -> dict[str, Any]:
    payload = _payload(approval)
    to = str(payload.get("to") or payload.get("to_phone") or payload.get("phone") or "").strip()
    text = str(payload.get("text") or payload.get("body") or payload.get("message") or "").strip()
    approved_text = str(approval.summary or "").strip()
    if not to:
        return _error("outbound_message", "the target number is missing from the approval payload")
    if not text:
        return _error("outbound_message", "the message text is missing from the approval payload")
    if approved_text and approved_text != text:
        return _error(
            "outbound_message",
            "the queued message text does not match the text the owner approved, refusing to send",
        )
    channel = channel_repo.get_by_business(session, business.id)
    if channel is None:
        return _error("outbound_message", "no whatsapp channel is attached to this business")
    conversation_id = payload.get("conversation_id")
    conversation = None
    if conversation_id:
        conversation = conversation_repo.get(session, business.id, int(conversation_id))
    if conversation is None:
        contact_name = str(payload.get("contact_name") or "")
        contact = contact_repo.get_or_create(session, business.id, to, contact_name)
        conversation = conversation_repo.get_or_create(session, business.id, contact.id)
    message = message_repo.create(
        session,
        commit=False,
        business_id=business.id,
        conversation_id=conversation.id,
        wa_message_id=None,
        direction="outbound",
        body=text,
        message_type="text",
        media_asset_id=None,
    )
    message_id = message.id
    session.commit()
    client = build_client(channel)
    response = client.send_text(to, text)
    wa_message_id = _message_id_from_response(response)
    try:
        delivered = session.get(Message, message_id)
        if delivered is not None:
            delivered.wa_message_id = wa_message_id
            session.add(delivered)
            session.commit()
    except Exception:
        _rollback(session)
        logger.exception("the delivery outcome of message %s could not be stored", message_id)
    return {
        "status": "sent",
        "kind": "outbound_message",
        "to": to,
        "message_id": wa_message_id,
        "record_id": message_id,
        "conversation_id": conversation.id,
    }


def _module_has_status(session: Session, business_id: int, module_key: str) -> bool:
    module = module_repo.get(session, business_id, module_key)
    if module is None:
        return False
    return any(
        isinstance(field, dict) and str(field.get("key")) == "status" for field in module.fields_json or []
    )


def _module_records(session: Session, business_id: int, module_key: str) -> list[Record]:
    statement = (
        select(Record)
        .where(Record.business_id == business_id, Record.module_key == module_key)
        .order_by(Record.id)
    )
    return list(session.exec(statement).all())


def _match_record(records: list[Record], key: str) -> Record | None:
    needle = key.strip().casefold()
    if not needle:
        return None
    for record in records:
        data = record.data_json if isinstance(record.data_json, dict) else {}
        sku = data.get("sku")
        if sku is not None and str(sku).strip().casefold() == needle:
            return record
    for record in records:
        data = record.data_json if isinstance(record.data_json, dict) else {}
        for candidate in (data.get("name"), record.title):
            if candidate is None:
                continue
            if str(candidate).strip().casefold() == needle:
                return record
    return None


def _handle_stock_adjustment(
    session: Session,
    business: Business,
    approval: Approval,
    actor: str,
) -> dict[str, Any]:
    payload = _payload(approval)
    try:
        return _apply_stock_deltas(session, business, payload)
    except ApprovalFailure as exc:
        _rollback(session)
        return _error("stock_adjustment", str(exc))


def _create_new_item(
    session: Session,
    business: Business,
    module_key: str,
    delta: dict[str, Any],
    key: str,
    tracks_status: bool,
) -> Record:
    sku_value = str(delta.get("sku") or key).strip()
    name_value = str(delta.get("name") or "").strip() or sku_value
    title = str(delta.get("title") or "").strip() or sku_value
    data: dict[str, Any] = {"sku": sku_value, "name": name_value}
    unit = delta.get("unit")
    if unit:
        data["unit"] = str(unit)
    rate = _to_float(delta.get("rate"))
    if rate is not None:
        data["price"] = rate
    status = _stock_status(0.0, 0.0) if tracks_status else "new"
    return record_repo.create(
        session,
        commit=False,
        business_id=business.id,
        module_key=module_key,
        title=title,
        status=status,
        data_json=data,
    )


def _apply_stock_deltas(
    session: Session,
    business: Business,
    payload: dict[str, Any],
) -> dict[str, Any]:
    module_key = str(payload.get("module_key") or payload.get("module") or DEFAULT_STOCK_MODULE).strip()
    deltas = payload.get("deltas")
    if deltas is None:
        deltas = payload.get("adjustments")
    if deltas is None and (payload.get("sku") or payload.get("item") or payload.get("name")):
        deltas = [payload]
    if not isinstance(deltas, list) or not deltas:
        raise ApprovalFailure("no stock deltas were queued for this approval")
    records = _module_records(session, business.id, module_key)
    tracks_status = _module_has_status(session, business.id, module_key)
    new_item = bool(payload.get("new_item"))
    applied: list[dict[str, Any]] = []
    for delta in deltas:
        if not isinstance(delta, dict):
            raise ApprovalFailure("a stock delta was not a valid object")
        key = str(delta.get("sku") or delta.get("item") or delta.get("name") or "").strip()
        if not key:
            raise ApprovalFailure("a stock delta did not name an item")
        raw_delta = delta.get("delta")
        if raw_delta is None:
            raw_delta = delta.get("qty")
        value = _to_float(raw_delta)
        if value is None or value == 0:
            raise ApprovalFailure(f"the stock delta for {key} did not carry a non zero quantity")
        record = _match_record(records, key)
        if record is None:
            if not new_item:
                raise ApprovalFailure(f"no inventory item with that name exists: '{key}'")
            record = _create_new_item(session, business, module_key, delta, key, tracks_status)
            records.append(record)
        data = dict(record.data_json or {})
        before = _to_float(data.get("qty"))
        before = before if before is not None else 0.0
        after = before + value
        data["qty"] = after
        unit = delta.get("unit")
        if unit:
            data["unit"] = str(unit)
        rate = _to_float(delta.get("rate"))
        if rate is not None:
            data["price"] = rate
        reorder = _to_float(data.get("reorder_level"))
        reorder = reorder if reorder is not None else 0.0
        fields: dict[str, Any] = {"title": record.title, "data_json": data}
        if tracks_status:
            fields["status"] = _stock_status(after, reorder)
        record_repo.update(session, record, commit=False, **fields)
        applied.append(
            {
                "item": key,
                "delta": value,
                "record_id": record.id,
                "qty_before": before,
                "qty_after": after,
            }
        )
    result: dict[str, Any] = {
        "status": "applied",
        "kind": "stock_adjustment",
        "module_key": module_key,
        "count": len(applied),
        "reason": str(payload.get("reason") or ""),
        "applied": applied,
    }
    order = order_from_payload(payload)
    if order:
        result["order"] = complete_order(session, business, order)
    session.commit()
    return result


def _handle_record_change(
    session: Session,
    business: Business,
    approval: Approval,
    actor: str,
) -> dict[str, Any]:
    payload = _payload(approval)
    module_key = str(payload.get("module_key") or payload.get("module") or "").strip()
    action = str(payload.get("action") or "").strip().lower()
    if not module_key:
        return _error("record_change", "the module key is missing from the approval payload")
    if action not in ("create", "update"):
        return _error("record_change", "the record change action must be create or update")
    data = payload.get("data")
    if data is None:
        data = {}
    if not isinstance(data, dict):
        return _error("record_change", "the record data must be an object")
    title = payload.get("title")
    status = payload.get("status")
    if action == "create":
        record = record_repo.create(
            session,
            commit=False,
            business_id=business.id,
            module_key=module_key,
            title=str(title or ""),
            status=str(status or "new"),
            data_json=data,
        )
        session.commit()
        return {
            "status": "applied",
            "kind": "record_change",
            "action": "create",
            "module_key": module_key,
            "record_id": record.id,
        }
    raw_id = payload.get("record_id")
    if raw_id is None:
        return _error("record_change", "the record id is missing from the approval payload")
    try:
        record_id = int(raw_id)
    except (TypeError, ValueError):
        return _error("record_change", "the record id was not a number")
    record = record_repo.get(session, business.id, record_id)
    if record is None:
        return _error("record_change", "the record to update was not found")
    merged = dict(record.data_json)
    merged.update(data)
    updated = record_repo.update(
        session,
        record,
        commit=False,
        title=str(title) if title is not None else record.title,
        status=str(status) if status is not None else record.status,
        data_json=merged,
    )
    session.commit()
    return {
        "status": "applied",
        "kind": "record_change",
        "action": "update",
        "module_key": module_key,
        "record_id": updated.id,
    }


def _handle_custom(
    session: Session,
    business: Business,
    approval: Approval,
    actor: str,
) -> dict[str, Any]:
    payload = _payload(approval)
    return {
        "status": "recorded",
        "kind": "custom",
        "note": approval.decision_note or "",
        "payload_keys": sorted(str(key) for key in payload.keys()),
    }


register_handler("outbound_message", _handle_outbound_message)
register_handler("stock_adjustment", _handle_stock_adjustment)
register_handler("record_change", _handle_record_change)
register_handler("custom", _handle_custom)


def _store_outcome(
    session: Session,
    business: Business,
    approval_id: int | None,
    outcome: str,
    result: dict[str, Any],
) -> None:
    if approval_id is None:
        return
    status = STATUS_APPROVED if outcome == "success" else STATUS_FAILED
    try:
        finalize_approval(session, business, approval_id, status, result)
    except Exception:
        _rollback(session)
        logger.exception("approval %s outcome could not be stored", approval_id)


def _emit_outcome(
    session: Session,
    business: Business,
    approval_id: int | None,
    actor: str,
    title: str,
    summary: str,
    kind: str,
    outcome: str,
    result: dict[str, Any],
) -> None:
    if outcome == "error":
        event_title = f"Approval failed for {actor}: {title}"
        detail = str(result.get("error", ""))
    else:
        event_title = f"Approval executed by {actor}: {title}"
        detail = summary
    try:
        emit(
            session,
            business.id,
            EVENT_KIND,
            actor,
            event_title,
            detail,
            {
                "approval_id": approval_id,
                "kind": kind,
                "actor": actor,
                "outcome": outcome,
                "status": result.get("status"),
            },
        )
    except Exception:
        _rollback(session)
        logger.exception("approval %s event could not be emitted", approval_id)


def execute_approval(
    session: Session,
    business: Business,
    approval: Approval,
    actor: str = DEFAULT_ACTOR,
) -> dict[str, Any]:
    kind = ""
    approval_id: int | None = None
    try:
        kind = (approval.kind or "").strip()
        approval_id = approval.id
        title = approval.title or kind
        summary = approval.summary or ""
        return _execute_claimed_approval(session, business, approval, actor, kind, approval_id, title, summary)
    except Exception as exc:
        _rollback(session)
        logger.exception("approval %s could not be executed", approval_id)
        return {
            "status": "error",
            "kind": kind,
            "error": f"{type(exc).__name__}: {exc}",
        }


def _execute_claimed_approval(
    session: Session,
    business: Business,
    approval: Approval,
    actor: str,
    kind: str,
    approval_id: int | None,
    title: str,
    summary: str,
) -> dict[str, Any]:
    try:
        claimed = claim_approval(session, business, approval)
    except Exception:
        _rollback(session)
        logger.exception("approval %s could not be claimed", approval_id)
        return {
            "status": "error",
            "kind": kind,
            "error": "the approval could not be claimed for execution",
        }
    if not claimed:
        if is_stale_execution(approval):
            result = {
                "status": "error",
                "kind": kind,
                "error": STALE_EXECUTION_ERROR,
                "error_code": CONFLICT_ERROR_CODE,
            }
            fail_stale_execution(session, business, approval, STALE_EXECUTION_ERROR)
            _store_outcome(session, business, approval_id, "error", result)
            _emit_outcome(session, business, approval_id, actor, title, summary, kind, "error", result)
            return result
        return {
            "status": "error",
            "kind": kind,
            "error": "the approval is already being executed or has been decided",
            "error_code": CONFLICT_ERROR_CODE,
        }
    handler = get_handler(kind)
    if handler is None:
        result: dict[str, Any] = _error(
            kind,
            f"no executor is registered for the approval kind '{kind}'. "
            f"Registered kinds are: {', '.join(registered_kinds())}",
        )
        outcome = "error"
    else:
        outcome = "success"
        try:
            handler_result = handler(session, business, approval, actor)
        except Exception as exc:
            _rollback(session)
            logger.exception("approval %s could not be executed", approval_id)
            result = _error(kind, f"{type(exc).__name__}: {exc}")
            outcome = "error"
        else:
            if not isinstance(handler_result, dict):
                result = _error(kind, "the approval handler did not return a result object")
                outcome = "error"
            elif handler_result.get("status") == "error":
                result = dict(handler_result)
                outcome = "error"
            else:
                handler_status = str(handler_result.get("status") or "applied")
                result = {name: value for name, value in handler_result.items() if name != "status"}
                result["status"] = "executed"
                result["handler_status"] = handler_status
    result.setdefault("kind", kind)
    _store_outcome(session, business, approval_id, outcome, result)
    _emit_outcome(session, business, approval_id, actor, title, summary, kind, outcome, result)
    return result


__all__ = [
    "ApprovalHandler",
    "build_client",
    "execute_approval",
    "get_handler",
    "register_handler",
    "registered_kinds",
]
