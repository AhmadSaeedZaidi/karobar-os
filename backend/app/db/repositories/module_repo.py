from __future__ import annotations

from typing import Any

from sqlmodel import Session, select

from app.models import Module


def list_for_business(session: Session, business_id: int) -> list[Module]:
    statement = select(Module).where(Module.business_id == business_id).order_by(Module.position, Module.id)
    return list(session.exec(statement).all())


def get(session: Session, business_id: int, key: str) -> Module | None:
    return session.exec(select(Module).where(Module.business_id == business_id, Module.key == key)).first()


def create(session: Session, *, commit: bool = True, **fields: Any) -> Module:
    module = Module(**fields)
    session.add(module)
    session.flush()
    session.refresh(module)
    if commit:
        session.commit()
    return module


def delete_for_business(session: Session, business_id: int, *, commit: bool = True) -> None:
    for module in list_for_business(session, business_id):
        session.delete(module)
    if commit:
        session.commit()
