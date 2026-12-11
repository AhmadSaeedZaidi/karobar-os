from __future__ import annotations

from typing import Any

from app.db.repositories import conversation_repo
from app.services.agent.tools.base import ToolContext
from app.services.events import emit

HANDOVER_SCHEMA = {
    "type": "object",
    "properties": {
        "reason": {"type": "string", "description": "Why a person should take over this chat."},
    },
    "required": ["reason"],
}


def handover_to_human(context: ToolContext, arguments: dict[str, Any]) -> dict[str, Any]:
    session = context.session
    business = context.business
    reason = str(arguments.get("reason") or "").strip() or "the customer asked for a person"
    conversation_repo.set_status(session, context.conversation, "handover")
    emit(
        session,
        business.id,
        "agent.handover",
        "agent",
        "Chat handed over to a person",
        reason,
        {"conversation_id": context.conversation.id, "reason": reason},
    )
    return {"status": "handover", "reason": reason, "conversation_id": context.conversation.id}
