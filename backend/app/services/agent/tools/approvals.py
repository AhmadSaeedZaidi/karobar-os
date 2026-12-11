from __future__ import annotations

from typing import Any

from app.db.repositories import approval_repo
from app.services.agent.tools.base import ToolContext
from app.services.events import emit

APPROVAL_KINDS = ("outbound_message", "stock_adjustment", "record_change", "custom")
MAX_OUTBOUND_TEXT = 4000
MAX_SUMMARY = 8000
MAX_TITLE = 255

KIND_PURPOSE = {
    "outbound_message": (
        "queue a WhatsApp message to a number other than the current chat, sent only after the owner approves it"
    ),
    "stock_adjustment": (
        "queue a change to the stock of one or more items, applied only after the owner approves it"
    ),
    "record_change": (
        "queue a record to create or update, written only after the owner approves it"
    ),
    "custom": (
        "record the owner's decision only, no action is performed by the approval itself"
    ),
}

REQUEST_APPROVAL_SCHEMA = {
    "type": "object",
    "properties": {
        "kind": {
            "type": "string",
            "enum": list(APPROVAL_KINDS),
            "description": (
                "What the owner is asked to approve. "
                "outbound_message: "
                + KIND_PURPOSE["outbound_message"]
                + ". stock_adjustment: "
                + KIND_PURPOSE["stock_adjustment"]
                + ". record_change: "
                + KIND_PURPOSE["record_change"]
                + ". custom: "
                + KIND_PURPOSE["custom"]
                + "."
            ),
        },
        "title": {"type": "string", "description": "What the owner is being asked to approve."},
        "summary": {"type": "string", "description": "One or two lines explaining the action."},
        "payload": {
            "type": "object",
            "description": (
                "Structured details the owner needs to decide, in the shape the kind expects. "
                "record_change takes module_key, action (create or update), title, status, data and "
                "record_id. stock_adjustment takes module, reason and deltas with sku and delta. "
                "outbound_message takes to_phone and text."
            ),
        },
    },
    "required": ["kind", "title", "summary"],
}

SEND_WHATSAPP_SCHEMA = {
    "type": "object",
    "properties": {
        "to_phone": {"type": "string", "description": "WhatsApp number to message, digits only."},
        "text": {"type": "string", "description": "Message text to send."},
    },
    "required": ["to_phone", "text"],
}


def request_approval(context: ToolContext, arguments: dict[str, Any]) -> dict[str, Any]:
    session = context.session
    business = context.business
    kind = str(arguments.get("kind") or "").strip()
    title = str(arguments.get("title") or "").strip()
    summary = str(arguments.get("summary") or "").strip()
    payload = arguments.get("payload")
    if not kind:
        return {"error": "kind is required"}
    if kind not in APPROVAL_KINDS:
        return {"error": f"kind must be one of {', '.join(APPROVAL_KINDS)}"}
    if not title:
        return {"error": "title is required"}
    if len(title) > MAX_TITLE:
        return {"error": f"title must be {MAX_TITLE} characters or fewer"}
    if len(summary) > MAX_SUMMARY:
        return {"error": f"summary must be {MAX_SUMMARY} characters or fewer"}
    if payload is not None and not isinstance(payload, dict):
        return {"error": "payload must be an object"}
    approval = approval_repo.create(
        session,
        business_id=business.id,
        kind=kind,
        title=title,
        summary=summary,
        payload_json=payload if payload is not None else {},
        status="pending",
    )
    emit(
        session,
        business.id,
        "agent.approval_requested",
        "agent",
        f"Approval queued: {title}",
        summary,
        {"approval_id": approval.id, "kind": kind},
    )
    return {"approval_id": approval.id, "kind": kind, "status": "pending"}


def send_whatsapp(context: ToolContext, arguments: dict[str, Any]) -> dict[str, Any]:
    session = context.session
    business = context.business
    to_phone = str(arguments.get("to_phone") or "").strip()
    text = str(arguments.get("text") or "").strip()
    if not to_phone:
        return {"error": "to_phone is required"}
    if not text:
        return {"error": "text is required"}
    if len(text) > MAX_OUTBOUND_TEXT:
        return {"error": f"text must be {MAX_OUTBOUND_TEXT} characters or fewer"}
    approval = approval_repo.create(
        session,
        business_id=business.id,
        kind="outbound_message",
        title="Outbound WhatsApp message needs approval",
        summary=text,
        payload_json={"to_phone": to_phone, "text": text},
        status="pending",
    )
    emit(
        session,
        business.id,
        "agent.approval_requested",
        "agent",
        "Outbound WhatsApp message queued for approval",
        text,
        {"approval_id": approval.id, "kind": "outbound_message"},
    )
    return {
        "approval_id": approval.id,
        "status": "pending",
        "sent": False,
        "reason": "messages to other numbers are always queued for the owner to approve",
    }
