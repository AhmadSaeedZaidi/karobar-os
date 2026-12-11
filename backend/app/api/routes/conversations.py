from __future__ import annotations

from fastapi import APIRouter, HTTPException, Query, status

from app.api.deps import CurrentBusiness, SessionDep
from app.api.payloads import message_payload
from app.api.schemas import MessageOut, MessagesResponse
from app.db.repositories import conversation_repo, media_repo, message_repo

router = APIRouter(tags=["conversations"])


@router.get("/conversations/{conversation_id}/messages", response_model=MessagesResponse)
def conversation_messages(
    conversation_id: int,
    business: CurrentBusiness,
    session: SessionDep,
    limit: int = Query(50, ge=1, le=200),
) -> MessagesResponse:
    conversation = conversation_repo.get(session, business.id, conversation_id)
    if conversation is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Conversation not found")
    messages = message_repo.list_for_conversation(session, conversation.id, limit)
    items: list[MessageOut] = []
    for message in messages:
        asset = None
        if message.media_asset_id is not None:
            asset = media_repo.get(session, business.id, message.media_asset_id)
        items.append(MessageOut(**message_payload(message, asset)))
    return MessagesResponse(messages=items)
