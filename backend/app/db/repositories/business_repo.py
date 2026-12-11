from __future__ import annotations

from typing import Any

from sqlmodel import Session, select

from app.models import Business


def get(session: Session, business_id: int) -> Business | None:
    return session.get(Business, business_id)


def get_by_slug(session: Session, slug: str) -> Business | None:
    return session.exec(select(Business).where(Business.slug == slug)).first()


def get_by_owner(session: Session, owner_id: int) -> Business | None:
    return session.exec(select(Business).where(Business.owner_id == owner_id).order_by(Business.id)).first()


def create(session: Session, *, commit: bool = True, **fields: Any) -> Business:
    business = Business(**fields)
    session.add(business)
    session.flush()
    session.refresh(business)
    if commit:
        session.commit()
    return business


def update(session: Session, business: Business, *, commit: bool = True, **fields: Any) -> Business:
    for name, value in fields.items():
        setattr(business, name, value)
    session.add(business)
    session.flush()
    session.refresh(business)
    if commit:
        session.commit()
    return business
