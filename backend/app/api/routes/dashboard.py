from __future__ import annotations

from fastapi import APIRouter, Query

from app.api.deps import CurrentBusiness, SessionDep
from app.api.payloads import (
    approval_payload,
    business_payload,
    channel_payload,
    conversation_payload,
    event_payload,
    module_payload,
)
from app.api.schemas import (
    ApprovalOut,
    BusinessOut,
    ChannelOut,
    ConversationOut,
    DashboardState,
    EventOut,
    ModuleOut,
    StatsOut,
)
from app.core.config import get_settings
from app.db.repositories import (
    approval_repo,
    channel_repo,
    conversation_repo,
    event_repo,
    message_repo,
    module_repo,
    record_repo,
)
from app.models import Contact

router = APIRouter(tags=["dashboard"])

EVENT_LIMIT = 100
CONVERSATION_LIMIT = 20
APPROVAL_LIMIT = 50


@router.get("/dashboard/state", response_model=DashboardState)
def dashboard_state(
    business: CurrentBusiness,
    session: SessionDep,
    since: int = Query(0, ge=0),
) -> DashboardState:
    modules = module_repo.list_for_business(session, business.id)
    channel = channel_repo.get_by_business(session, business.id)
    records = record_repo.list_all(session, business.id)
    by_module: dict[str, dict[str, int]] = {}
    for record in records:
        bucket = by_module.setdefault(record.module_key, {"total": 0})
        bucket["total"] += 1
        bucket[record.status] = bucket.get(record.status, 0) + 1
    approvals = approval_repo.list_all(session, business.id, APPROVAL_LIMIT)
    pending_approvals = len(approval_repo.list_pending(session, business.id))
    conversations = conversation_repo.list_recent(session, business.id, CONVERSATION_LIMIT)
    events = event_repo.list_since(session, business.id, since, EVENT_LIMIT)
    cursor = events[-1].id if events else since
    open_conversations = sum(1 for conversation in conversations if conversation.status == "open")
    conversation_items: list[ConversationOut] = []
    for conversation in conversations:
        contact = session.get(Contact, conversation.contact_id)
        last_message = message_repo.last_for_conversation(session, conversation.id)
        conversation_items.append(
            ConversationOut(
                **conversation_payload(
                    conversation,
                    contact.display_name if contact else "",
                    contact.wa_id if contact else "",
                    last_message.body if last_message else "",
                )
            )
        )
    return DashboardState(
        business=BusinessOut(**business_payload(business)),
        channel=ChannelOut(**channel_payload(channel)) if channel is not None else None,
        modules=[
            ModuleOut(**module_payload(module, by_module.get(module.key, {}).get("total", 0)))
            for module in modules
        ],
        stats=StatsOut(
            total_records=len(records),
            pending_approvals=pending_approvals,
            open_conversations=open_conversations,
            by_module=by_module,
        ),
        events=[EventOut(**event_payload(event)) for event in events],
        approvals=[ApprovalOut(**approval_payload(approval)) for approval in approvals],
        conversations=conversation_items,
        cursor=cursor,
        simulator_enabled=get_settings().demo_simulator_enabled,
    )
