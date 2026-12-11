from __future__ import annotations

from typing import Any

from app.services.agent.providers.base import (
    LLMResponse,
    text_block,
    thinking_block,
    tool_use_block,
)


class ScriptedProvider:
    def __init__(self, responses: list[LLMResponse] | None = None) -> None:
        self.responses: list[LLMResponse] = list(responses or [])
        self.calls: list[dict[str, Any]] = []
        self.vision_calls: list[dict[str, Any]] = []
        self._index = 0

    def complete(
        self,
        system: str,
        messages: list[dict[str, Any]],
        tools: list[dict[str, Any]],
        max_tokens: int,
    ) -> LLMResponse:
        self.calls.append(
            {
                "system": system,
                "messages": messages,
                "tools": tools,
                "max_tokens": max_tokens,
            }
        )
        if not self.responses:
            return LLMResponse(content=[text_block("")], stop_reason="end_turn")
        response = self.responses[min(self._index, len(self.responses) - 1)]
        self._index += 1
        return response

    def complete_vision(
        self,
        system: str,
        image_bytes: bytes,
        mime_type: str,
        instruction: str,
        max_tokens: int,
    ) -> LLMResponse:
        self.vision_calls.append(
            {
                "system": system,
                "mime_type": mime_type,
                "instruction": instruction,
                "max_tokens": max_tokens,
                "size": len(image_bytes),
            }
        )
        if not self.responses:
            return LLMResponse(content=[text_block("")], stop_reason="end_turn")
        response = self.responses[min(self._index, len(self.responses) - 1)]
        self._index += 1
        return response


def text_response(text: str, stop_reason: str = "end_turn") -> LLMResponse:
    return LLMResponse(content=[text_block(text)], stop_reason=stop_reason)


def tool_response(
    name: str,
    arguments: dict[str, Any],
    tool_use_id: str = "toolu_scripted_1",
    thinking: str | None = None,
    signature: str = "sig-scripted",
) -> LLMResponse:
    blocks: list[dict[str, Any]] = []
    if thinking is not None:
        blocks.append(thinking_block(thinking, signature))
    blocks.append(tool_use_block(tool_use_id, name, arguments))
    return LLMResponse(content=blocks, stop_reason="tool_use")
