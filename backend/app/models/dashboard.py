from __future__ import annotations

from datetime import datetime

from sqlalchemy import JSON, Column, DateTime, Index, UniqueConstraint
from sqlmodel import Field

from app.models.base import TimestampMixin, utcnow


class Module(TimestampMixin, table=True):
    __tablename__ = "module"
    __table_args__ = (UniqueConstraint("business_id", "key", name="uq_module_business_key"),)

    id: int | None = Field(default=None, primary_key=True)
    business_id: int = Field(foreign_key="business.id", index=True)
    key: str = Field(max_length=64)
    title: str = Field(max_length=120)
    kind: str = Field(default="table", max_length=16)
    fields_json: list = Field(default_factory=list, sa_column=Column(JSON))
    config_json: dict = Field(default_factory=dict, sa_column=Column(JSON))
    position: int = Field(default=0)


class Record(TimestampMixin, table=True):
    __tablename__ = "record"
    __table_args__ = (Index("ix_record_business_module", "business_id", "module_key"),)

    id: int | None = Field(default=None, primary_key=True)
    business_id: int = Field(foreign_key="business.id", index=True)
    module_key: str = Field(max_length=64, index=True)
    title: str = Field(default="", max_length=255)
    status: str = Field(default="new", max_length=32)
    data_json: dict = Field(default_factory=dict, sa_column=Column(JSON))
    updated_at: datetime = Field(default_factory=utcnow, sa_column=Column(DateTime(timezone=True)))


class Approval(TimestampMixin, table=True):
    __tablename__ = "approval"

    id: int | None = Field(default=None, primary_key=True)
    business_id: int = Field(foreign_key="business.id", index=True)
    kind: str = Field(max_length=64)
    title: str = Field(max_length=255)
    summary: str = Field(default="", max_length=2000)
    payload_json: dict = Field(default_factory=dict, sa_column=Column(JSON))
    status: str = Field(default="pending", max_length=32)
    decision_note: str | None = Field(default=None, max_length=2000)
    result_json: dict = Field(default_factory=dict, sa_column=Column(JSON))
    decided_at: datetime | None = Field(default=None)


class Event(TimestampMixin, table=True):
    __tablename__ = "event"
    __table_args__ = (Index("ix_event_business_id_id", "business_id", "id"),)

    id: int | None = Field(default=None, primary_key=True)
    business_id: int = Field(foreign_key="business.id", index=True)
    kind: str = Field(max_length=64)
    actor: str = Field(default="system", max_length=32)
    title: str = Field(max_length=255)
    detail: str = Field(default="", max_length=4000)
    payload_json: dict = Field(default_factory=dict, sa_column=Column(JSON))


class AgentConfig(TimestampMixin, table=True):
    __tablename__ = "agentconfig"

    id: int | None = Field(default=None, primary_key=True)
    business_id: int = Field(foreign_key="business.id", unique=True)
    system_prompt: str = Field(default="", max_length=20000)
    tools_json: list = Field(default_factory=list, sa_column=Column(JSON))
    model: str = Field(default="minimax", max_length=64)
    settings_json: dict = Field(default_factory=dict, sa_column=Column(JSON))
    updated_at: datetime = Field(default_factory=utcnow, sa_column=Column(DateTime(timezone=True)))
