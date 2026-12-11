from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from typing import Any

from sqlmodel import Session

from app.models import Business, Contact, Conversation, Message, WhatsappChannel


@dataclass
class ToolContext:
    session: Session
    business: Business
    channel: WhatsappChannel | None
    conversation: Conversation
    contact: Contact
    message: Message


ToolHandler = Callable[[ToolContext, dict[str, Any]], dict[str, Any]]


@dataclass(frozen=True)
class ToolSpec:
    name: str
    description: str
    schema: dict[str, Any]
    handler: ToolHandler

    def definition(self) -> dict[str, Any]:
        return {
            "name": self.name,
            "description": self.description,
            "input_schema": self.schema,
        }
