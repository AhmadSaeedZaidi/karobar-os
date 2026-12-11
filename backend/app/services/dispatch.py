from __future__ import annotations

import logging
from typing import Any

from sqlmodel import Session

from app.models import Approval, Business, Contact, Conversation, Message, WhatsappChannel

logger = logging.getLogger(__name__)


def run_agent(
    session: Session,
    business: Business,
    channel: WhatsappChannel | None,
    conversation: Conversation,
    contact: Contact,
    message: Message,
) -> None:
    try:
        from app.services.agent.runtime import handle_inbound_message
    except ImportError as exc:
        logger.warning("agent runtime is not installed yet: %s", exc)
        return
    handle_inbound_message(session, business, channel, conversation, contact, message)


def run_approval(session: Session, business: Business, approval: Approval) -> dict[str, Any]:
    try:
        from app.services.approvals.executor import execute_approval
    except ImportError as exc:
        logger.warning("approval executor is not installed yet: %s", exc)
        return {"status": "executor_unavailable"}
    result = execute_approval(session, business, approval)
    return result if isinstance(result, dict) else {"status": "executed", "result": result}
