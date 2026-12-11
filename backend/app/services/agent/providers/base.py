from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Protocol, runtime_checkable


@dataclass
class LLMResponse:
    content: list[dict[str, Any]]
    stop_reason: str | None = None
    usage: dict[str, int] = field(default_factory=dict)
    model: str = ""


class ProviderError(RuntimeError):
    pass


class ProviderAuthenticationError(ProviderError):
    pass


class ProviderQuotaError(ProviderError):
    pass


class ProviderUnavailableError(ProviderError):
    pass


@runtime_checkable
class LLMProvider(Protocol):
    def complete(
        self,
        system: str,
        messages: list[dict[str, Any]],
        tools: list[dict[str, Any]],
        max_tokens: int,
    ) -> LLMResponse:
        ...

    def complete_vision(
        self,
        system: str,
        image_bytes: bytes,
        mime_type: str,
        instruction: str,
        max_tokens: int,
    ) -> LLMResponse:
        ...


def text_block(text: str) -> dict[str, Any]:
    return {"type": "text", "text": text}


def thinking_block(thinking: str, signature: str) -> dict[str, Any]:
    return {"type": "thinking", "thinking": thinking, "signature": signature}


def tool_use_block(tool_use_id: str, name: str, arguments: dict[str, Any]) -> dict[str, Any]:
    return {"type": "tool_use", "id": tool_use_id, "name": name, "input": arguments}


def text_from_content(content: list[dict[str, Any]]) -> str:
    parts = [str(block.get("text") or "") for block in content if block.get("type") == "text"]
    return "\n".join(part for part in parts if part.strip()).strip()


def tool_calls_from_content(content: list[dict[str, Any]]) -> list[dict[str, Any]]:
    return [block for block in content if block.get("type") == "tool_use"]


def thinking_blocks_from_content(content: list[dict[str, Any]]) -> list[dict[str, Any]]:
    return [block for block in content if block.get("type") in ("thinking", "redacted_thinking")]
