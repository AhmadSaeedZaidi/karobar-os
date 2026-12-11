from __future__ import annotations

from dataclasses import dataclass
from dataclasses import field as dataclass_field
from typing import Any

TOOL_LIST_RECORDS = "list_records"
TOOL_GET_RECORD = "get_record"
TOOL_CREATE_RECORD = "create_record"
TOOL_UPDATE_RECORD = "update_record"
TOOL_CREATE_ORDER = "create_order"
TOOL_ADJUST_STOCK = "adjust_stock"
TOOL_REQUEST_APPROVAL = "request_approval"
TOOL_SEND_WHATSAPP = "send_whatsapp"
TOOL_HANDOVER = "handover_to_human"

ALL_TOOLS = [
    TOOL_LIST_RECORDS,
    TOOL_GET_RECORD,
    TOOL_CREATE_RECORD,
    TOOL_UPDATE_RECORD,
    TOOL_CREATE_ORDER,
    TOOL_ADJUST_STOCK,
    TOOL_REQUEST_APPROVAL,
    TOOL_SEND_WHATSAPP,
    TOOL_HANDOVER,
]

BASE_TOOLS = [
    TOOL_LIST_RECORDS,
    TOOL_GET_RECORD,
    TOOL_CREATE_RECORD,
    TOOL_UPDATE_RECORD,
    TOOL_REQUEST_APPROVAL,
    TOOL_SEND_WHATSAPP,
    TOOL_HANDOVER,
]


def field(
    key: str,
    label: str,
    field_type: str,
    required: bool = False,
    show: bool = True,
    options: list[str] | None = None,
) -> dict[str, Any]:
    payload: dict[str, Any] = {
        "key": key,
        "label": label,
        "type": field_type,
        "required": required,
        "show": show,
    }
    if options:
        payload["options"] = options
    return payload


def module_config(primary_field: str, status_field: str = "status") -> dict[str, Any]:
    return {"primary_field": primary_field, "status_field": status_field, "demo_data": True}


def seed(title: str, status: str, data: dict[str, Any]) -> dict[str, Any]:
    payload = dict(data)
    payload["demo_data"] = True
    return {"title": title, "status": status, "data": payload}


@dataclass(frozen=True)
class ModuleSpec:
    key: str
    title: str
    kind: str
    fields: list[dict[str, Any]]
    config: dict[str, Any]
    seed_records: list[dict[str, Any]] = dataclass_field(default_factory=list)


@dataclass(frozen=True)
class TemplateSpec:
    key: str
    name: str
    tagline: str
    description: str
    tracks: list[str]
    modules: list[ModuleSpec]
    tools: list[str]
    system_prompt: str
    sample_messages: list[str]
