from __future__ import annotations

import uuid

from fastapi import APIRouter, HTTPException, Response, status

from app.api.deps import SESSION_COOKIE, CurrentBusiness, CurrentUser, SessionDep
from app.api.payloads import business_payload, channel_payload, user_payload
from app.api.schemas import AuthResponse, LoginRequest, MeResponse, SignupRequest
from app.core.config import get_settings
from app.core.security import create_access_token, hash_password, verify_password
from app.db.repositories import business_repo, channel_repo, user_repo

router = APIRouter(prefix="/auth", tags=["auth"])

COOKIE_MAX_AGE = 60 * 60 * 24 * 14


def slugify(value: str) -> str:
    cleaned = "".join(character if character.isalnum() else "-" for character in value.strip().lower())
    parts = [part for part in cleaned.split("-") if part]
    return "-".join(parts) or "business"


def unique_slug(session: SessionDep, name: str) -> str:
    base = slugify(name)
    if business_repo.get_by_slug(session, base) is None:
        return base
    return f"{base}-{uuid.uuid4().hex[:6]}"


def set_session_cookie(response: Response, user_id: int) -> None:
    settings = get_settings()
    response.set_cookie(
        SESSION_COOKIE,
        create_access_token(user_id),
        httponly=True,
        samesite="lax",
        secure=not settings.is_local,
        max_age=COOKIE_MAX_AGE,
        path="/",
    )


@router.post("/signup", response_model=AuthResponse, status_code=status.HTTP_201_CREATED)
def signup(payload: SignupRequest, response: Response, session: SessionDep) -> AuthResponse:
    email = payload.email.strip().lower()
    if user_repo.get_by_email(session, email) is not None:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="An account with this email already exists")
    user = user_repo.create(
        session,
        email=email,
        password_hash=hash_password(payload.password),
        full_name=payload.full_name.strip(),
    )
    business = business_repo.create(
        session,
        owner_id=user.id,
        name=payload.business_name.strip(),
        slug=unique_slug(session, payload.business_name),
        status="onboarding",
    )
    set_session_cookie(response, user.id)
    return AuthResponse(user=user_payload(user), business=business_payload(business))


@router.post("/login", response_model=AuthResponse)
def login(payload: LoginRequest, response: Response, session: SessionDep) -> AuthResponse:
    user = user_repo.get_by_email(session, payload.email.strip().lower())
    if user is None or not verify_password(payload.password, user.password_hash):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Email or password is incorrect")
    business = business_repo.get_by_owner(session, user.id)
    if business is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Business not found for this account")
    set_session_cookie(response, user.id)
    return AuthResponse(user=user_payload(user), business=business_payload(business))


@router.post("/logout", status_code=status.HTTP_204_NO_CONTENT)
def logout() -> Response:
    response = Response(status_code=status.HTTP_204_NO_CONTENT)
    response.delete_cookie(SESSION_COOKIE, path="/")
    return response


@router.get("/me", response_model=MeResponse)
def me(user: CurrentUser, business: CurrentBusiness, session: SessionDep) -> MeResponse:
    channel = channel_repo.get_by_business(session, business.id)
    return MeResponse(
        user=user_payload(user),
        business=business_payload(business),
        channel=channel_payload(channel),
    )
