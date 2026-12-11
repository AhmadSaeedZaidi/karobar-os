from __future__ import annotations

import uuid

from fastapi import APIRouter, File, Form, HTTPException, UploadFile, status

from app.api.deps import CurrentBusiness, SessionDep
from app.api.payloads import event_payload, message_payload
from app.api.schemas import EventOut, MessageOut, SimulatorMessageRequest, SimulatorResponse
from app.core.config import get_settings
from app.core.crypto import encrypt
from app.db.repositories import channel_repo, event_repo
from app.models import WhatsappChannel, utcnow
from app.services.whatsapp.inbound import process_inbound
from app.services.whatsapp.parsers import ParsedMessage

router = APIRouter(prefix="/simulator", tags=["simulator"])

EVENT_LIMIT = 100


def ensure_channel(session: SessionDep, business: CurrentBusiness) -> WhatsappChannel:
    channel = channel_repo.get_by_business(session, business.id)
    if channel is not None:
        return channel
    settings = get_settings()
    return channel_repo.create(
        session,
        business_id=business.id,
        phone_number=settings.demo_whatsapp_phone_number or "0000000000",
        phone_number_id=f"demo-simulator-{business.id}",
        waba_id=None,
        access_token=encrypt(settings.demo_whatsapp_access_token or ""),
        verify_token=settings.whatsapp_verify_token,
        status="demo",
        attached_at=utcnow(),
    )


def guard_simulator() -> None:
    if not get_settings().demo_simulator_enabled:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="The demo simulator is disabled")


@router.post("/message", response_model=SimulatorResponse)
def simulate_message(
    payload: SimulatorMessageRequest,
    business: CurrentBusiness,
    session: SessionDep,
) -> SimulatorResponse:
    guard_simulator()
    channel = ensure_channel(session, business)
    parsed = ParsedMessage(
        kind="text",
        body=payload.text,
        wa_message_id=f"sim-{uuid.uuid4().hex}",
        wa_id=payload.from_phone.strip(),
        display_name=payload.from_name.strip(),
        timestamp=utcnow(),
        phone_number_id=channel.phone_number_id,
    )
    before = event_repo.latest_id(session, business.id)
    result = process_inbound(session, channel, parsed)
    events = event_repo.list_since(session, business.id, before, EVENT_LIMIT)
    return SimulatorResponse(
        message=MessageOut(**message_payload(result.message)),
        events=[EventOut(**event_payload(event)) for event in events],
    )


@router.post("/media", response_model=SimulatorResponse)
async def simulate_media(
    business: CurrentBusiness,
    session: SessionDep,
    file: UploadFile = File(...),
    from_name: str = Form(...),
    from_phone: str = Form(...),
    caption: str | None = Form(None),
) -> SimulatorResponse:
    guard_simulator()
    channel = ensure_channel(session, business)
    content = await file.read()
    mime_type = file.content_type or "application/octet-stream"
    parsed = ParsedMessage(
        kind="image",
        body=caption or "",
        caption=caption,
        wa_message_id=f"sim-{uuid.uuid4().hex}",
        wa_id=from_phone.strip(),
        display_name=from_name.strip(),
        timestamp=utcnow(),
        phone_number_id=channel.phone_number_id,
    )
    before = event_repo.latest_id(session, business.id)
    result = process_inbound(session, channel, parsed, media_bytes=content, media_mime=mime_type)
    events = event_repo.list_since(session, business.id, before, EVENT_LIMIT)
    return SimulatorResponse(
        message=MessageOut(**message_payload(result.message)),
        events=[EventOut(**event_payload(event)) for event in events],
    )
