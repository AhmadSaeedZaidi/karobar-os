from __future__ import annotations

from typing import Any

from app.core.config import get_settings
from app.services.agent.providers.base import (
    LLMResponse,
    ProviderAuthenticationError,
    ProviderQuotaError,
    ProviderUnavailableError,
)

AUTH_CODES = ("AccessDeniedException", "UnrecognizedClientException", "InvalidSignatureException")
QUOTA_CODES = (
    "ThrottlingException",
    "ServiceQuotaExceededException",
    "TooManyRequestsException",
    "RequestLimitExceeded",
)


class BedrockProvider:
    def __init__(self, model_id: str | None = None, region: str | None = None) -> None:
        settings = get_settings()
        self.model_id = model_id or settings.bedrock_model_id
        self.region = region or settings.aws_region
        self._client: Any = None

    def _runtime(self) -> Any:
        if self._client is None:
            import boto3

            self._client = boto3.client("bedrock-runtime", region_name=self.region)
        return self._client

    def complete(
        self,
        system: str,
        messages: list[dict[str, Any]],
        tools: list[dict[str, Any]],
        max_tokens: int,
    ) -> LLMResponse:
        payload: dict[str, Any] = {
            "modelId": self.model_id,
            "messages": to_bedrock_messages(messages),
            "inferenceConfig": {"maxTokens": max_tokens},
        }
        if system:
            payload["system"] = [{"text": system}]
        if tools:
            payload["toolConfig"] = {"tools": [to_bedrock_tool(tool) for tool in tools]}
        try:
            response = self._runtime().converse(**payload)
        except Exception as exc:
            raise translate_error(exc) from exc
        return from_bedrock(response)

    def complete_vision(
        self,
        system: str,
        image_bytes: bytes,
        mime_type: str,
        instruction: str,
        max_tokens: int,
    ) -> LLMResponse:
        image_format = "png"
        lowered = (mime_type or "").lower()
        if "jpeg" in lowered or "jpg" in lowered:
            image_format = "jpeg"
        elif "webp" in lowered:
            image_format = "webp"
        elif "gif" in lowered:
            image_format = "gif"
        payload: dict[str, Any] = {
            "modelId": self.model_id,
            "messages": [
                {
                    "role": "user",
                    "content": [
                        {"image": {"format": image_format, "source": {"bytes": image_bytes}}},
                        {"text": instruction},
                    ],
                }
            ],
            "inferenceConfig": {"maxTokens": max_tokens},
        }
        if system:
            payload["system"] = [{"text": system}]
        try:
            response = self._runtime().converse(**payload)
        except Exception as exc:
            raise translate_error(exc) from exc
        return from_bedrock(response)


def to_bedrock_tool(tool: dict[str, Any]) -> dict[str, Any]:
    schema = tool.get("input_schema") or tool.get("inputSchema") or {"type": "object", "properties": {}}
    return {
        "toolSpec": {
            "name": str(tool.get("name") or ""),
            "description": str(tool.get("description") or ""),
            "inputSchema": {"json": schema},
        }
    }


def to_bedrock_messages(messages: list[dict[str, Any]]) -> list[dict[str, Any]]:
    converted: list[dict[str, Any]] = []
    for message in messages:
        role = "assistant" if message.get("role") == "assistant" else "user"
        content = message.get("content")
        if isinstance(content, str):
            blocks: list[dict[str, Any]] = [{"type": "text", "text": content}]
        elif isinstance(content, list):
            blocks = [block for block in content if isinstance(block, dict)]
        else:
            blocks = []
        bedrock_blocks: list[dict[str, Any]] = []
        for block in blocks:
            bedrock_blocks.extend(to_bedrock_blocks(block))
        if bedrock_blocks:
            converted.append({"role": role, "content": bedrock_blocks})
    return converted


def to_bedrock_blocks(block: dict[str, Any]) -> list[dict[str, Any]]:
    kind = block.get("type")
    if kind == "text":
        return [{"text": str(block.get("text") or "")}]
    if kind == "thinking":
        return [
            {
                "reasoningContent": {
                    "reasoningText": {
                        "text": str(block.get("thinking") or ""),
                        "signature": str(block.get("signature") or ""),
                    }
                }
            }
        ]
    if kind == "tool_use":
        return [
            {
                "toolUse": {
                    "toolUseId": str(block.get("id") or ""),
                    "name": str(block.get("name") or ""),
                    "input": block.get("input") or {},
                }
            }
        ]
    if kind == "tool_result":
        raw = block.get("content")
        if isinstance(raw, list):
            text = "\n".join(str(part.get("text") or "") for part in raw if isinstance(part, dict))
        else:
            text = str(raw or "")
        return [{"toolResult": {"toolUseId": str(block.get("tool_use_id") or ""), "content": [{"text": text}]}}]
    return []


def from_bedrock(response: dict[str, Any]) -> LLMResponse:
    output = response.get("output") or {}
    message = output.get("message") or {}
    blocks: list[dict[str, Any]] = []
    for block in message.get("content") or []:
        if "text" in block:
            blocks.append({"type": "text", "text": str(block.get("text") or "")})
        elif "toolUse" in block:
            use = block["toolUse"] or {}
            blocks.append(
                {
                    "type": "tool_use",
                    "id": str(use.get("toolUseId") or ""),
                    "name": str(use.get("name") or ""),
                    "input": use.get("input") or {},
                }
            )
        elif "reasoningContent" in block:
            reasoning = (block["reasoningContent"] or {}).get("reasoningText") or {}
            blocks.append(
                {
                    "type": "thinking",
                    "thinking": str(reasoning.get("text") or ""),
                    "signature": str(reasoning.get("signature") or ""),
                }
            )
    usage = response.get("usage") or {}
    return LLMResponse(
        content=blocks,
        stop_reason=response.get("stopReason"),
        usage={
            "input_tokens": int(usage.get("inputTokens") or 0),
            "output_tokens": int(usage.get("outputTokens") or 0),
        },
        model=str(response.get("modelId") or ""),
    )


def translate_error(exc: Exception) -> Exception:
    response = getattr(exc, "response", None)
    if not isinstance(response, dict):
        return ProviderUnavailableError(str(exc))
    code = str(((response.get("Error") or {}).get("Code")) or "")
    status = int(((response.get("ResponseMetadata") or {}).get("HTTPStatusCode")) or 0)
    if code in AUTH_CODES or status in (401, 403):
        return ProviderAuthenticationError(str(exc))
    if code in QUOTA_CODES or status == 429:
        return ProviderQuotaError(str(exc))
    if status >= 500:
        return ProviderUnavailableError(str(exc))
    return exc
