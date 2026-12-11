from __future__ import annotations

from datetime import datetime
from typing import Any, Literal

from pydantic import BaseModel, EmailStr, Field


class HealthResponse(BaseModel):
    status: str
    version: str
    database: str


class UserOut(BaseModel):
    id: int
    email: str
    full_name: str
    created_at: datetime


class BusinessOut(BaseModel):
    id: int
    name: str
    slug: str
    template_key: str | None
    status: str
    created_at: datetime


class ChannelOut(BaseModel):
    id: int
    phone_number: str
    phone_number_id: str
    waba_id: str | None
    status: str
    attached_at: datetime


class SignupRequest(BaseModel):
    email: EmailStr
    password: str = Field(min_length=8, max_length=128)
    full_name: str = Field(min_length=1, max_length=200)
    business_name: str = Field(min_length=1, max_length=200)


class LoginRequest(BaseModel):
    email: EmailStr
    password: str = Field(min_length=1, max_length=128)


class AuthResponse(BaseModel):
    user: UserOut
    business: BusinessOut


class MeResponse(BaseModel):
    user: UserOut
    business: BusinessOut
    channel: ChannelOut | None


class WhatsAppOption(BaseModel):
    phone_number: str
    phone_number_id: str
    label: str


class WhatsAppOptionsResponse(BaseModel):
    mode: str
    options: list[WhatsAppOption]


class WhatsAppAttachRequest(BaseModel):
    phone_number: str = Field(min_length=3, max_length=32)
    phone_number_id: str = Field(min_length=3, max_length=64)
    access_token: str | None = None
    waba_id: str | None = None


class WebhookInfo(BaseModel):
    url: str
    verify_token: str


class WhatsAppAttachResponse(BaseModel):
    channel: ChannelOut
    webhook: WebhookInfo


class TemplateFieldOut(BaseModel):
    key: str
    label: str
    type: str
    required: bool = False
    show: bool = True
    options: list[str] | None = None


class TemplateModuleOut(BaseModel):
    key: str
    title: str
    kind: str
    fields: list[dict[str, Any]]
    config: dict[str, Any]
    seed_records: list[dict[str, Any]]


class TemplateOut(BaseModel):
    key: str
    name: str
    tagline: str
    description: str
    tracks: list[str]
    modules: list[TemplateModuleOut]
    tools: list[str]
    sample_messages: list[str]


class TemplateSelectRequest(BaseModel):
    template_key: str = Field(min_length=1, max_length=64)


class ModuleOut(BaseModel):
    id: int
    key: str
    title: str
    kind: str
    fields: list[dict[str, Any]]
    config: dict[str, Any]
    position: int
    record_count: int = 0


class AgentOut(BaseModel):
    id: int
    model: str
    tools: list[str]
    system_prompt: str


class ProvisionResponse(BaseModel):
    business: BusinessOut
    modules: list[ModuleOut]
    agent: AgentOut


class StatsOut(BaseModel):
    total_records: int
    pending_approvals: int
    open_conversations: int
    by_module: dict[str, dict[str, int]]


class EventOut(BaseModel):
    id: int
    kind: str
    actor: str
    title: str
    detail: str
    payload: dict[str, Any]
    created_at: datetime


class ApprovalOut(BaseModel):
    id: int
    kind: str
    title: str
    summary: str
    payload: dict[str, Any]
    status: str
    decision_note: str | None
    result: dict[str, Any]
    decided_at: datetime | None
    created_at: datetime


class ConversationOut(BaseModel):
    id: int
    contact_name: str
    wa_id: str
    status: str
    last_message_at: datetime | None
    last_message: str


class DashboardState(BaseModel):
    business: BusinessOut
    channel: ChannelOut | None
    modules: list[ModuleOut]
    stats: StatsOut
    events: list[EventOut]
    approvals: list[ApprovalOut]
    conversations: list[ConversationOut]
    cursor: int
    simulator_enabled: bool


class RecordOut(BaseModel):
    id: int
    module_key: str
    title: str
    status: str
    data: dict[str, Any]
    created_at: datetime
    updated_at: datetime


class RecordsResponse(BaseModel):
    records: list[RecordOut]


class CreateRecordRequest(BaseModel):
    module_key: str = Field(min_length=1, max_length=64)
    title: str | None = None
    status: str | None = None
    data: dict[str, Any] = Field(default_factory=dict)


class UpdateRecordRequest(BaseModel):
    title: str | None = None
    status: str | None = None
    data: dict[str, Any] | None = None


class MediaOut(BaseModel):
    id: int
    mime_type: str
    size_bytes: int
    extracted_text: str
    structured_json: dict[str, Any] | None


class MessageOut(BaseModel):
    id: int
    direction: str
    body: str
    message_type: str
    media_asset_id: int | None
    media: MediaOut | None = None
    created_at: datetime


class MessagesResponse(BaseModel):
    messages: list[MessageOut]


class DecideRequest(BaseModel):
    decision: Literal["approve", "reject"]
    note: str | None = None


class DecisionResponse(BaseModel):
    approval: ApprovalOut
    result: dict[str, Any]


class SimulatorMessageRequest(BaseModel):
    from_name: str = Field(min_length=1, max_length=120)
    from_phone: str = Field(min_length=3, max_length=64)
    text: str = Field(min_length=1, max_length=4000)


class SimulatorResponse(BaseModel):
    message: MessageOut
    events: list[EventOut]
