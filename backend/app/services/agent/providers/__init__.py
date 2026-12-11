from __future__ import annotations

import logging
from typing import Any

from app.core.config import get_settings
from app.services.agent.providers.base import (
    LLMProvider,
    LLMResponse,
    ProviderAuthenticationError,
    ProviderError,
    ProviderQuotaError,
    ProviderUnavailableError,
)
from app.services.agent.providers.bedrock import BedrockProvider
from app.services.agent.providers.minimax import MiniMaxProvider
from app.services.agent.providers.scripted import ScriptedProvider

logger = logging.getLogger(__name__)

FALLBACK_ERRORS = (ProviderAuthenticationError, ProviderQuotaError)


class FallbackProvider:
    def __init__(self, primary: LLMProvider, secondary: LLMProvider) -> None:
        self.primary = primary
        self.secondary = secondary

    def complete(
        self,
        system: str,
        messages: list[dict[str, Any]],
        tools: list[dict[str, Any]],
        max_tokens: int,
    ) -> LLMResponse:
        try:
            return self.primary.complete(system, messages, tools, max_tokens)
        except FALLBACK_ERRORS as exc:
            logger.warning("primary provider rejected the request, using fallback: %s", exc)
        return self.secondary.complete(system, messages, tools, max_tokens)

    def complete_vision(
        self,
        system: str,
        image_bytes: bytes,
        mime_type: str,
        instruction: str,
        max_tokens: int,
    ) -> LLMResponse:
        try:
            return self.primary.complete_vision(system, image_bytes, mime_type, instruction, max_tokens)
        except FALLBACK_ERRORS as exc:
            logger.warning("primary provider rejected the request, using fallback: %s", exc)
        return self.secondary.complete_vision(system, image_bytes, mime_type, instruction, max_tokens)


def get_provider() -> LLMProvider:
    settings = get_settings()
    name = (settings.llm_provider or "minimax").strip().lower()
    if name == "scripted":
        return ScriptedProvider()
    if name == "bedrock":
        return FallbackProvider(BedrockProvider(), MiniMaxProvider())
    return FallbackProvider(MiniMaxProvider(), BedrockProvider())


__all__ = [
    "BedrockProvider",
    "FallbackProvider",
    "LLMProvider",
    "LLMResponse",
    "MiniMaxProvider",
    "ProviderAuthenticationError",
    "ProviderError",
    "ProviderQuotaError",
    "ProviderUnavailableError",
    "ScriptedProvider",
    "get_provider",
]
