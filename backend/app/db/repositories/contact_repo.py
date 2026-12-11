from __future__ import annotations

from sqlmodel import Session, select

from app.models import Contact


def get_or_create(session: Session, business_id: int, wa_id: str, display_name: str = "") -> Contact:
    existing = session.exec(select(Contact).where(Contact.business_id == business_id, Contact.wa_id == wa_id)).first()
    if existing is not None:
        if display_name and not existing.display_name:
            existing.display_name = display_name
            session.add(existing)
            session.commit()
            session.refresh(existing)
        return existing
    contact = Contact(business_id=business_id, wa_id=wa_id, display_name=display_name or "")
    session.add(contact)
    session.commit()
    session.refresh(contact)
    return contact
