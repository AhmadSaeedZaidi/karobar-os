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
    channel = channel_repo.get_by_business(session, business.id)
    options: list[WhatsAppOption] = []
    if settings.demo_whatsapp_phone_number and settings.demo_whatsapp_phone_number_id:
        options.append(
            WhatsAppOption(
                phone_number=settings.demo_whatsapp_phone_number,
                phone_number_id=settings.demo_whatsapp_phone_number_id,
                label="Demo sandbox number",
            )
        )
    live_id = settings.live_whatsapp_phone_number_id
    owns_live = channel is not None and channel.phone_number_id == live_id
    offers_live = bool(live_id) and bool(settings.live_whatsapp_phone_number)
    if offers_live and settings.live_whatsapp_attach_open and not owns_live:
        options.append(
            WhatsAppOption(
                phone_number=settings.live_whatsapp_phone_number,
                phone_number_id=live_id,
                label="Live WhatsApp number",
            )
        )
    if channel is not None:
        options.append(
            WhatsAppOption(
                phone_number=channel.phone_number,
                phone_number_id=channel.phone_number_id,
                label="Attached number",
            )
        )
    if not options:
        mode = "manual"
    elif offers_live and settings.live_whatsapp_attach_open and not owns_live:
        mode = "live"
    else:
        mode = "demo"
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
    live_id = settings.live_whatsapp_phone_number_id
    is_live_number = bool(live_id) and requested_id == live_id
    is_demo_number = (
        bool(settings.demo_whatsapp_phone_number_id)
        and requested_id == settings.demo_whatsapp_phone_number_id
        and not is_live_number
    )
    fields: dict[str, object] = {
        "phone_number": payload.phone_number.strip(),
        "phone_number_id": f"demo-{business.id}" if is_demo_number else requested_id,
        "waba_id": payload.waba_id,
        "status": "demo" if is_demo_number else "connected",
    }
    if is_live_number:
        owns_live = existing is not None and existing.phone_number_id == live_id
        if not settings.live_whatsapp_access_token:
            raise HTTPException(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                detail="The live WhatsApp number has no access token configured",
            )
        if not settings.live_whatsapp_attach_open and not owns_live:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="That WhatsApp number is already attached",
            )
        fields["phone_number"] = settings.live_whatsapp_phone_number or payload.phone_number.strip()
        fields["waba_id"] = settings.live_whatsapp_waba_id or payload.waba_id
        fields["access_token"] = encrypt(settings.live_whatsapp_access_token)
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
