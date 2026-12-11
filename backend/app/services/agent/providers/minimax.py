from __future__ import annotations

import base64
from typing import Any

from app.core.config import get_settings
from app.services.agent.providers.base import (
    LLMResponse,
    ProviderAuthenticationError,
    ProviderQuotaError,
    ProviderUnavailableError,
)

BALANCE_MARKERS = ("balance", "insufficient", "quota", "arrears", "recharge")


class MiniMaxProvider:
    def __init__(
        self,
        api_key: str | None = None,
        base_url: str | None = None,
        model: str | None = None,
    ) -> None:
        settings = get_settings()
        self.api_key = api_key if api_key is not None else settings.minimax_api_key
        self.base_url = (base_url or settings.minimax_base_url).rstrip("/")
        self.model = model or settings.minimax_model
        self._client: Any = None

    def _sdk(self) -> Any:
        if self._client is None:
            import anthropic

            self._client = anthropic.Anthropic(
                api_key=self.api_key,
                base_url=self.base_url,
                max_retries=1,
                timeout=60.0,
            )
        return self._client

    def complete(
        self,
        system: str,
        messages: list[dict[str, Any]],
        tools: list[dict[str, Any]],
        max_tokens: int,
    ) -> LLMResponse:
        payload: dict[str, Any] = {
            "model": self.model,
            "max_tokens": max_tokens,
            "system": system,
            "messages": messages,
        }
        if tools:
            payload["tools"] = tools
        try:
            response = self._sdk().messages.create(**payload)
        except Exception as exc:
            raise translate_error(exc) from exc
        return to_response(response)

    def complete_vision(
        self,
        system: str,
        image_bytes: bytes,
        mime_type: str,
        instruction: str,
        max_tokens: int,
    ) -> LLMResponse:
        media_type = mime_type or "image/png"
        if "/" in media_type:
            media_type = media_type.split("/", 1)[1]
        content = [
            {
                "type": "image",
                "source": {
                    "type": "base64",
                    "media_type": media_type,
                    "data": base64.b64encode(image_bytes).decode("ascii"),
                },
            },
            {"type": "text", "text": instruction},
        ]
        payload: dict[str, Any] = {
            "model": self.model,
            "max_tokens": max_tokens,
            "system": system,
            "messages": [{"role": "user", "content": content}],
        }
        try:
            response = self._sdk().messages.create(**payload)
        except Exception as exc:
            raise translate_error(exc) from exc
        return to_response(response)


def to_response(response: Any) -> LLMResponse:
    blocks: list[dict[str, Any]] = []
    for block in getattr(response, "content", []) or []:
        kind = getattr(block, "type", "")
        if kind == "text":
            blocks.append({"type": "text", "text": getattr(block, "text", "")})
        elif kind == "thinking":
            blocks.append(
                {
                    "type": "thinking",
                    "thinking": getattr(block, "thinking", ""),
                    "signature": getattr(block, "signature", "") or "",
                }
            )
        elif kind == "redacted_thinking":
            blocks.append({"type": "redacted_thinking", "data": getattr(block, "data", "")})
        elif kind == "tool_use":
            blocks.append(
                {
                    "type": "tool_use",
                    "id": getattr(block, "id", ""),
                    "name": getattr(block, "name", ""),
                    "input": getattr(block, "input", {}) or {},
                }
            )
        elif isinstance(block, dict):
            blocks.append(block)
    usage = getattr(response, "usage", None)
    usage_map: dict[str, int] = {}
    if usage is not None:
        usage_map["input_tokens"] = int(getattr(usage, "input_tokens", 0) or 0)
        usage_map["output_tokens"] = int(getattr(usage, "output_tokens", 0) or 0)
    return LLMResponse(
        content=blocks,
        stop_reason=getattr(response, "stop_reason", None),
        usage=usage_map,
        model=str(getattr(response, "model", "") or ""),
    )


def translate_error(exc: Exception) -> Exception:
    import anthropic

    status = getattr(exc, "status_code", None)
    message = str(exc).lower()
    if isinstance(exc, anthropic.AuthenticationError) or status in (401, 403):
        return ProviderAuthenticationError(str(exc))
    if isinstance(exc, anthropic.PermissionDeniedError):
        return ProviderAuthenticationError(str(exc))
    if isinstance(exc, anthropic.RateLimitError) or status == 429 or status == 402:
        return ProviderQuotaError(str(exc))
    if any(marker in message for marker in BALANCE_MARKERS):
        return ProviderQuotaError(str(exc))
    if isinstance(exc, anthropic.APIConnectionError):
        return ProviderUnavailableError(str(exc))
    if isinstance(exc, anthropic.APIStatusError) and status is not None and status >= 500:
        return ProviderUnavailableError(str(exc))
    return exc
