from __future__ import annotations

from typing import Annotated

from fastapi import Cookie, Depends, HTTPException, status
from sqlmodel import Session

from app.core.security import decode_access_token
from app.db.repositories import business_repo, user_repo
from app.db.session import get_session
from app.models import Business, User

SESSION_COOKIE = "karobar_session"

SessionDep = Annotated[Session, Depends(get_session)]


def get_current_user(
    session: SessionDep,
    token: Annotated[str | None, Cookie(alias=SESSION_COOKIE)] = None,
) -> User:
    if not token:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Not authenticated")
    payload = decode_access_token(token)
    subject = payload.get("sub") if payload else None
    try:
        user_id = int(subject) if subject is not None else 0
    except (TypeError, ValueError):
        user_id = 0
    user = user_repo.get_by_id(session, user_id) if user_id else None
    if user is None:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Session is invalid or expired")
    return user


def get_current_business(
    session: SessionDep,
    user: Annotated[User, Depends(get_current_user)],
) -> Business:
    business = business_repo.get_by_owner(session, user.id)
    if business is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Business not found")
    return business


CurrentUser = Annotated[User, Depends(get_current_user)]
CurrentBusiness = Annotated[Business, Depends(get_current_business)]
