from __future__ import annotations

from collections.abc import Callable
from typing import Any

from sqlmodel import Session

from app.models import Approval, Business

ApprovalHandler = Callable[[Session, Business, Approval, str], dict[str, Any]]

_HANDLERS: dict[str, ApprovalHandler] = {}


def register_handler(kind: str, handler: ApprovalHandler) -> None:
    _HANDLERS[kind] = handler


def unregister_handler(kind: str) -> None:
    _HANDLERS.pop(kind, None)


def get_handler(kind: str) -> ApprovalHandler | None:
    return _HANDLERS.get(kind)


def registered_kinds() -> list[str]:
    return sorted(_HANDLERS)
