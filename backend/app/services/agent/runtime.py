from __future__ import annotations

import json
import logging
from typing import Any

from sqlmodel import Session

from app.core.crypto import decrypt
from app.db.repositories import agent_config_repo, conversation_repo, media_repo, message_repo
from app.models import Business, Contact, Conversation, Message, WhatsappChannel
from app.services.agent.context import build_business_context, build_history
from app.services.agent.prompts import (
    build_system_prompt,
    detect_language,
    fallback_text,
    round_cap_text,
)
from app.services.agent.providers import get_provider
from app.services.agent.providers.base import text_from_content, tool_calls_from_content
from app.services.agent.tools import ToolContext, execute_tool, tool_definitions
from app.services.events import emit
from app.services.ocr.pipeline import process_media_asset
from app.services.whatsapp.client import WhatsAppClient

logger = logging.getLogger(__name__)

MAX_ROUNDS = 5
MAX_TOKENS = 1024
MAX_EVENT_DETAIL = 500
REPEATED_TOOL_ERROR = "this exact tool call was already made in this reply, so it was not run again"
SINGLE_RUN_TOOLS = ("create_order", "send_whatsapp", "handover_to_human")
FINAL_ROUND_TOOL_ERROR = (
    "no more tool calls are allowed in this reply, answer the customer now with what you already know"
)


def handle_inbound_message(
    session: Session,
    business: Business,
    channel: WhatsappChannel | None,
    conversation: Conversation,
    contact: Contact,
    message: Message,
) -> None:
    try:
        _run(session, business, channel, conversation, contact, message)
    except Exception as exc:
        logger.exception("agent run failed for message %s", getattr(message, "id", None))
        _emit_error(session, business, "runtime", exc)
        _deliver(
            session,
            business,
            channel,
            conversation,
            contact,
            fallback_text(detect_language(message.body or "")),
        )


def _run(
    session: Session,
    business: Business,
    channel: WhatsappChannel | None,
    conversation: Conversation,
    contact: Contact,
    message: Message,
) -> None:
    emit(
        session,
        business.id,
        "agent.inbound",
        "agent",
        "Agent received a message",
        (message.body or "")[:MAX_EVENT_DETAIL],
        {
            "message_id": message.id,
            "conversation_id": conversation.id,
            "message_type": message.message_type,
        },
    )
    _extract_media(session, business, conversation, contact, message)
    config = agent_config_repo.get(session, business.id)
    tenant_prompt = config.system_prompt if config is not None else ""
    enabled_tools = config.tools_json if config is not None and config.tools_json else None
    system = build_system_prompt(
        business.name,
        tenant_prompt,
        build_business_context(session, business),
    )
    tools = tool_definitions(enabled_tools)
    turns = build_history(session, business, conversation, message)
    provider = get_provider()
    reply = ""
    reached_cap = False
    executed: set[tuple[str, str]] = set()
    ran: set[str] = set()
    for round_index in range(MAX_ROUNDS):
        response = provider.complete(system, list(turns), tools, MAX_TOKENS)
        blocks = list(response.content or [])
        if blocks:
            turns.append({"role": "assistant", "content": blocks})
        calls = tool_calls_from_content(blocks)
        if not calls:
            reply = text_from_content(blocks)
            break
        results: list[dict[str, Any]] = []
        for call in calls:
            name = str(call.get("name") or "")
            arguments = call.get("input") or {}
            if not isinstance(arguments, dict):
                arguments = {}
            emit(
                session,
                business.id,
                "agent.tool_call",
                "agent",
                f"Tool call: {name}",
                _short(arguments),
                {"tool": name, "arguments": arguments, "tool_use_id": call.get("id")},
            )
            result = _run_tool(
                name,
                arguments,
                executed,
                ran,
                final_round=round_index == MAX_ROUNDS - 1,
                session=session,
                business=business,
                channel=channel,
                conversation=conversation,
                contact=contact,
                message=message,
            )
            emit(
                session,
                business.id,
                "agent.tool_result",
                "agent",
                f"Tool result: {name}",
                _short(result),
                {"tool": name, "result": result, "tool_use_id": call.get("id")},
            )
            results.append(
                {
                    "type": "tool_result",
                    "tool_use_id": str(call.get("id") or ""),
                    "content": json.dumps(result, ensure_ascii=False, default=str),
                }
            )
        turns.append({"role": "user", "content": results})
        if round_index == MAX_ROUNDS - 1:
            reply = _final_text(provider, system, turns, tools)
            reached_cap = not reply.strip()
            break
    if not reply.strip():
        language = detect_language(message.body or "")
        reply = round_cap_text(language) if reached_cap else fallback_text(language)
        emit(
            session,
            business.id,
            "agent.fallback",
            "agent",
            "Agent sent a fallback reply",
            reply,
            {
                "conversation_id": conversation.id,
                "stage": "round_cap" if reached_cap else "no_reply",
            },
        )
    _deliver(session, business, channel, conversation, contact, reply)


def _run_tool(
    name: str,
    arguments: dict[str, Any],
    executed: set[tuple[str, str]],
    ran: set[str],
    *,
    final_round: bool,
    session: Session,
    business: Business,
    channel: WhatsappChannel | None,
    conversation: Conversation,
    contact: Contact,
    message: Message,
) -> dict[str, Any]:
    key = (name, json.dumps(arguments, sort_keys=True, ensure_ascii=False, default=str))
    if key in executed:
        return {"error": REPEATED_TOOL_ERROR}
    if name in SINGLE_RUN_TOOLS and name in ran:
        return {"error": f"{name} already ran in this turn, so it was not run again"}
    if final_round:
        return {"error": FINAL_ROUND_TOOL_ERROR}
    executed.add(key)
    if name in SINGLE_RUN_TOOLS:
        ran.add(name)
    return execute_tool(
        name,
        ToolContext(
            session=session,
            business=business,
            channel=channel,
            conversation=conversation,
            contact=contact,
            message=message,
        ),
        arguments,
    )


def _final_text(
    provider: Any,
    system: str,
    turns: list[dict[str, Any]],
    tools: list[dict[str, Any]],
) -> str:
    response = provider.complete(system, list(turns), tools, MAX_TOKENS)
    return text_from_content(list(response.content or []))


def _extract_media(
    session: Session,
    business: Business,
    conversation: Conversation,
    contact: Contact,
    message: Message,
) -> None:
    if not message.media_asset_id:
        return
    if str(message.message_type or "").strip().lower() != "image":
        return
    try:
        asset = media_repo.get(session, business.id, message.media_asset_id)
        if asset is None:
            return
        if (asset.extracted_text or "").strip() or asset.structured_json:
            return
        process_media_asset(session, business, asset, conversation, contact, message)
    except Exception as exc:
        logger.exception("image extraction failed for message %s", getattr(message, "id", None))
        _emit_error(session, business, "ocr", exc)


def _deliver(
    session: Session,
    business: Business,
    channel: WhatsappChannel | None,
    conversation: Conversation,
    contact: Contact,
    text: str,
) -> None:
    body = (text or "").strip()
    if not body:
        body = fallback_text("english")
    delivery = _send(channel, contact, body)
    outbound = message_repo.create(
        session,
        business_id=business.id,
        conversation_id=conversation.id,
        direction="outbound",
        body=body,
        message_type="text",
    )
    conversation_repo.touch(session, conversation)
    emit(
        session,
        business.id,
        "agent.reply",
        "agent",
        "Agent replied to the customer",
        body[:MAX_EVENT_DETAIL],
        {
            "message_id": outbound.id,
            "conversation_id": conversation.id,
            "delivered": bool(delivery.get("sent")),
            "mode": str(delivery.get("mode") or "cloud"),
        },
    )
    if not delivery.get("sent"):
        emit(
            session,
            business.id,
            "agent.error",
            "agent",
            "Reply was not delivered",
            str(delivery.get("reason") or "")[:MAX_EVENT_DETAIL],
            {"conversation_id": conversation.id, "stage": "delivery"},
        )


def _send(channel: WhatsappChannel | None, contact: Contact, text: str) -> dict[str, Any]:
    if channel is None or str(channel.status or "").strip().lower() == "demo":
        return {"sent": True, "mode": "simulator"}
    try:
        token = decrypt(channel.access_token)
    except Exception as exc:
        return {"sent": False, "mode": "cloud", "reason": f"stored channel token cannot be read: {exc}"}
    if not token:
        return {"sent": False, "mode": "cloud", "reason": "the channel has no whatsapp access token"}
    try:
        client = WhatsAppClient(channel.phone_number_id, token)
        response = client.send_text(contact.wa_id, text)
    except Exception as exc:
        return {"sent": False, "mode": "cloud", "reason": str(exc)}
    return {"sent": True, "mode": "cloud", "response": response}


def _emit_error(session: Session, business: Business, stage: str, exc: Exception) -> None:
    try:
        emit(
            session,
            business.id,
            "agent.error",
            "agent",
            "Agent run failed",
            str(exc)[:MAX_EVENT_DETAIL],
            {"stage": stage, "error": exc.__class__.__name__},
        )
    except Exception:
        logger.exception("could not record the agent error event")


def _short(payload: Any) -> str:
    try:
        text = json.dumps(payload, ensure_ascii=False, default=str)
    except Exception:
        text = str(payload)
    return text[:MAX_EVENT_DETAIL]
