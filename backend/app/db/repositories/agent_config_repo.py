from __future__ import annotations

from datetime import UTC, datetime
from typing import Any

from sqlmodel import Session, select

from app.models import AgentConfig


def get(session: Session, business_id: int) -> AgentConfig | None:
    return session.exec(select(AgentConfig).where(AgentConfig.business_id == business_id)).first()


def upsert(session: Session, business_id: int, *, commit: bool = True, **fields: Any) -> AgentConfig:
    config = get(session, business_id)
    if config is None:
        config = AgentConfig(business_id=business_id)
        session.add(config)
    for name, value in fields.items():
        setattr(config, name, value)
    config.updated_at = datetime.now(UTC)
    session.add(config)
    session.flush()
    session.refresh(config)
    if commit:
        session.commit()
    return config
