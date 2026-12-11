from __future__ import annotations

from fastapi import APIRouter, HTTPException, Request, status
from sqlalchemy.exc import IntegrityError

from app.api.deps import CurrentBusiness, SessionDep
from app.api.payloads import channel_payload
from app.api.schemas import (
    WebhookInfo,
    WhatsAppAttachRequest,
    WhatsAppAttachResponse,
    WhatsAppOption,
    WhatsAppOptionsResponse,
)
from app.core.config import get_settings
from app.core.crypto import encrypt
from app.db.repositories import channel_repo
from app.models import utcnow

router = APIRouter(prefix="/onboarding", tags=["onboarding"])


@router.get("/whatsapp/options", response_model=WhatsAppOptionsResponse)
def whatsapp_options(business: CurrentBusiness, session: SessionDep) -> WhatsAppOptionsResponse:
    settings = get_settings()
    options: list[WhatsAppOption] = []
    if settings.demo_whatsapp_phone_number and settings.demo_whatsapp_phone_number_id:
        options.append(
            WhatsAppOption(
                phone_number=settings.demo_whatsapp_phone_number,
                phone_number_id=settings.demo_whatsapp_phone_number_id,
                label="Demo sandbox number",
            )
        )
    channel = channel_repo.get_by_business(session, business.id)
    if channel is not None:
        options.append(
            WhatsAppOption(
                phone_number=channel.phone_number,
                phone_number_id=channel.phone_number_id,
                label="Attached number",
            )
        )
    mode = "demo" if options else "manual"
    return WhatsAppOptionsResponse(mode=mode, options=options)


@router.post("/whatsapp", response_model=WhatsAppAttachResponse)
def attach_whatsapp(
    payload: WhatsAppAttachRequest,
    request: Request,
    business: CurrentBusiness,
    session: SessionDep,
) -> WhatsAppAttachResponse:
    settings = get_settings()
    existing = channel_repo.get_by_business(session, business.id)
    requested_id = payload.phone_number_id.strip()
    is_demo_number = bool(settings.demo_whatsapp_phone_number_id) and (
        requested_id == settings.demo_whatsapp_phone_number_id
    )
    fields: dict[str, object] = {
        "phone_number": payload.phone_number.strip(),
        "phone_number_id": f"demo-{business.id}" if is_demo_number else requested_id,
        "waba_id": payload.waba_id,
        "status": "demo" if is_demo_number else "connected",
    }
    if payload.access_token:
        fields["access_token"] = encrypt(payload.access_token)
    try:
        if existing is not None:
            channel = channel_repo.update(session, existing, **fields)
        else:
            fields.setdefault("access_token", encrypt(""))
            channel = channel_repo.create(
                session,
                business_id=business.id,
                verify_token=settings.whatsapp_verify_token,
                attached_at=utcnow(),
                **fields,
            )
    except IntegrityError as exc:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="That WhatsApp number is already attached",
        ) from exc
    base_url = settings.public_base_url.rstrip("/") or str(request.base_url).rstrip("/")
    return WhatsAppAttachResponse(
        channel=channel_payload(channel),
        webhook=WebhookInfo(
            url=f"{base_url}/api/v1/whatsapp/webhook",
            verify_token=settings.whatsapp_verify_token,
        ),
    )
