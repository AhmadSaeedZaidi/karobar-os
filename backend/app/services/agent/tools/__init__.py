from __future__ import annotations

from typing import Any

from app.services.agent.tools.approvals import (
    REQUEST_APPROVAL_SCHEMA,
    SEND_WHATSAPP_SCHEMA,
    request_approval,
    send_whatsapp,
)
from app.services.agent.tools.base import ToolContext, ToolSpec
from app.services.agent.tools.handover import HANDOVER_SCHEMA, handover_to_human
from app.services.agent.tools.orders import CREATE_ORDER_SCHEMA, create_order
from app.services.agent.tools.records import (
    CREATE_RECORD_SCHEMA,
    GET_RECORD_SCHEMA,
    LIST_RECORDS_SCHEMA,
    UPDATE_RECORD_SCHEMA,
    create_record,
    get_record,
    list_records,
    update_record,
)
from app.services.agent.tools.stock import ADJUST_STOCK_SCHEMA, adjust_stock

TOOLS: dict[str, ToolSpec] = {
    spec.name: spec
    for spec in [
        ToolSpec(
            name="list_records",
            description="Read the records of one dashboard module, for example the inventory or the orders.",
            schema=LIST_RECORDS_SCHEMA,
            handler=list_records,
        ),
        ToolSpec(
            name="get_record",
            description="Read one record of a module by its identifier.",
            schema=GET_RECORD_SCHEMA,
            handler=get_record,
        ),
        ToolSpec(
            name="create_record",
            description="Add a record to a module.",
            schema=CREATE_RECORD_SCHEMA,
            handler=create_record,
        ),
        ToolSpec(
            name="update_record",
            description="Change the status or the field values of one record.",
            schema=UPDATE_RECORD_SCHEMA,
            handler=update_record,
        ),
        ToolSpec(
            name="create_order",
            description=(
                "Take an order: check the stock of every item, reduce the inventory, write the order "
                "and the receipt, and return the receipt text."
            ),
            schema=CREATE_ORDER_SCHEMA,
            handler=create_order,
        ),
        ToolSpec(
            name="adjust_stock",
            description=(
                "Change the stock of one item. Large changes and unknown items are queued for the "
                "owner instead of being applied."
            ),
            schema=ADJUST_STOCK_SCHEMA,
            handler=adjust_stock,
        ),
        ToolSpec(
            name="request_approval",
            description=(
                "Queue a risky action for the owner to approve and pass the details in payload. "
                "Use kind outbound_message for a message to another number, stock_adjustment for a stock "
                "change, record_change for a record to create or update, or custom to only record the "
                "owner's decision."
            ),
            schema=REQUEST_APPROVAL_SCHEMA,
            handler=request_approval,
        ),
        ToolSpec(
            name="send_whatsapp",
            description=(
                "Send a WhatsApp message to a number other than the current chat. The message is always "
                "queued for the owner to approve and is never sent straight away."
            ),
            schema=SEND_WHATSAPP_SCHEMA,
            handler=send_whatsapp,
        ),
        ToolSpec(
            name="handover_to_human",
            description="Mark the conversation for a person to take over.",
            schema=HANDOVER_SCHEMA,
            handler=handover_to_human,
        ),
    ]
}


def tool_definitions(names: list[str] | None = None) -> list[dict[str, Any]]:
    if not names:
        return [spec.definition() for spec in TOOLS.values()]
    return [TOOLS[name].definition() for name in names if name in TOOLS]


def execute_tool(
    name: str,
    context: ToolContext,
    arguments: dict[str, Any],
) -> dict[str, Any]:
    spec = TOOLS.get(name)
    if spec is None:
        return {"error": f"unknown tool '{name}'"}
    if not isinstance(arguments, dict):
        return {"error": "tool arguments must be an object"}
    try:
        result = spec.handler(context, arguments)
    except Exception as exc:
        return {"error": str(exc) or exc.__class__.__name__}
    if not isinstance(result, dict):
        return {"result": result}
    return result


__all__ = [
    "TOOLS",
    "ToolContext",
    "ToolSpec",
    "execute_tool",
    "tool_definitions",
]
