from __future__ import annotations

from typing import Any

from sqlmodel import Session, select

from app.models import User


def get_by_email(session: Session, email: str) -> User | None:
    return session.exec(select(User).where(User.email == email.strip().lower())).first()


def get_by_id(session: Session, user_id: int) -> User | None:
    return session.get(User, user_id)


def create(session: Session, *, commit: bool = True, **fields: Any) -> User:
    user = User(**fields)
    session.add(user)
    session.flush()
    session.refresh(user)
    if commit:
        session.commit()
    return user
