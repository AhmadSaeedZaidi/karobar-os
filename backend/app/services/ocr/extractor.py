from __future__ import annotations

import json
import logging
import re
from typing import Any, Protocol

from app.core.config import ALLOWED_MEDIA_MIME_TYPES, normalize_media_mime

logger = logging.getLogger(__name__)

MAX_LINES = 60
MAX_TOKENS = 3000

SYSTEM_PROMPT = (
    "You are an inventory reader for small Pakistani shops. "
    "You look at photographs of supplier invoices, delivery notes and purchase bills "
    "and report the line items exactly as printed on the document."
)

INSTRUCTION = (
    "Read every line item visible in this photo of a supplier invoice or delivery note.\n"
    "Reply with one JSON object and nothing else. No prose, no markdown fences, no explanation.\n"
    "The object must have this exact shape:\n"
    '{"lines": [{"item": "...", "qty": 0, "unit": "...", "rate": 0}], "raw_text": "..."}\n'
    "Rules:\n"
    "- item: the item name exactly as printed.\n"
    "- item names may be Urdu, Roman Urdu or English, so keep the original wording and script.\n"
    "- qty: the delivered quantity as a positive number.\n"
    "- unit: the unit as printed, for example kg, bag, bottle, piece, dozen.\n"
    "- unit may be an empty string when no unit is shown.\n"
    "- rate: the unit price as a number. Use 0 when no price is shown.\n"
    "- raw_text: every piece of text you can read on the document, as plain text.\n"
    "- Include exactly one entry per visible line item.\n"
    "- Never invent, guess or merge rows that are not printed on the document.\n"
    "- Skip a line you cannot read instead of guessing its values.\n"
    "- Answer with valid JSON only."
)

_NUMBER_PATTERN = re.compile(r"-?\d+(?:[.,]\d+)?")
_FENCE_PATTERN = re.compile(r"^\s*```[A-Za-z0-9_+-]*\s*\n?(.*?)\n?\s*```\s*$", re.DOTALL)
_TRAILING_COMMA_PATTERN = re.compile(r",\s*([}\]])")


class VisionProvider(Protocol):
    def complete_vision(
        self,
        system: str,
        image_bytes: bytes,
        mime_type: str,
        instruction: str,
        max_tokens: int,
    ) -> Any: ...


def get_provider() -> VisionProvider:
    from app.services.agent.providers import get_provider as resolve_provider

    return resolve_provider()


def _to_float(value: Any) -> float | None:
    if isinstance(value, bool):
        return None
    if isinstance(value, (int, float)):
        return float(value)
    if isinstance(value, str):
        cleaned = value.strip().replace(",", "")
        if not cleaned:
            return None
        match = _NUMBER_PATTERN.search(cleaned)
        if match is None:
            return None
        try:
            return float(match.group(0))
        except ValueError:
            return None
    return None


def _strip_code_fences(text: str) -> str:
    stripped = text.strip()
    fenced = _FENCE_PATTERN.match(stripped)
    if fenced is not None:
        return fenced.group(1).strip()
    if stripped.startswith("```"):
        body = stripped[3:]
        body = re.sub(r"^[A-Za-z0-9_+-]*\s*\n?", "", body, count=1)
        return body.rsplit("```", 1)[0].strip()
    return stripped


def _extract_json_object(text: str) -> str | None:
    start = text.find("{")
    end = text.rfind("}")
    if start == -1 or end == -1 or end <= start:
        return None
    return text[start : end + 1]


def _collect_text(response: Any) -> str:
    blocks = getattr(response, "content", None)
    if blocks is None and isinstance(response, dict):
        blocks = response.get("content")
    if isinstance(blocks, str):
        return blocks
    if not isinstance(blocks, list):
        return ""
    parts: list[str] = []
    for block in blocks:
        if isinstance(block, dict):
            if block.get("type") == "text":
                parts.append(str(block.get("text", "")))
            continue
        if getattr(block, "type", None) == "text":
            parts.append(str(getattr(block, "text", "")))
    return "".join(parts)


def _parse_row(row: Any) -> tuple[dict[str, Any], bool] | None:
    if not isinstance(row, dict):
        return None
    item = row.get("item") or row.get("name") or row.get("title") or ""
    item = str(item).strip()
    if not item:
        return None
    quantity = row.get("qty")
    if quantity is None:
        quantity = row.get("quantity")
    qty = _to_float(quantity)
    if qty is None or qty <= 0:
        return None
    unit = row.get("unit")
    unit = str(unit).strip() if unit is not None else ""
    rate_value = row.get("rate")
    if rate_value is None:
        rate_value = row.get("price")
    rate = _to_float(rate_value)
    coerced = isinstance(quantity, str)
    if rate is None:
        rate = 0.0
        coerced = coerced or rate_value is not None
    if rate < 0:
        rate = 0.0
    return {"item": item, "qty": qty, "unit": unit, "rate": rate}, coerced


def _build_result(payload: dict[str, Any], fallback_text: str) -> dict[str, Any]:
    raw_rows = payload.get("lines")
    if raw_rows is None:
        raw_rows = payload.get("items")
    if not isinstance(raw_rows, list):
        return {
            "lines": [],
            "raw_text": fallback_text,
            "confidence": "low",
            "error": "the model output did not contain a lines array",
        }
    lines: list[dict[str, Any]] = []
    dropped = 0
    coerced = 0
    for row in raw_rows:
        parsed = _parse_row(row)
        if parsed is None:
            dropped += 1
            continue
        line, was_coerced = parsed
        if was_coerced:
            coerced += 1
        lines.append(line)
        if len(lines) >= MAX_LINES:
            break
    if len(raw_rows) > MAX_LINES:
        dropped += len(raw_rows) - MAX_LINES
    raw_text = payload.get("raw_text")
    if not isinstance(raw_text, str) or not raw_text.strip():
        raw_text = fallback_text
    confidence = "high"
    if not lines:
        confidence = "low"
    elif dropped > 0 or coerced > 0:
        confidence = "medium"
    result: dict[str, Any] = {"lines": lines, "raw_text": raw_text, "confidence": confidence, "dropped": dropped}
    if not lines and dropped > 0:
        result["error"] = "no line item with a positive quantity could be read"
    return result


def parse_model_output(raw_text: str) -> dict[str, Any]:
    cleaned = _strip_code_fences(raw_text)
    payload: Any = None
    try:
        payload = json.loads(cleaned)
    except (json.JSONDecodeError, ValueError):
        candidate = _extract_json_object(cleaned)
        if candidate is None:
            return {
                "lines": [],
                "raw_text": raw_text,
                "confidence": "low",
                "error": "the model output did not contain a JSON object",
            }
        try:
            payload = json.loads(_TRAILING_COMMA_PATTERN.sub(r"\1", candidate))
        except (json.JSONDecodeError, ValueError):
            return {
                "lines": [],
                "raw_text": raw_text,
                "confidence": "low",
                "error": "the model output was not valid JSON",
            }
    if not isinstance(payload, dict):
        return {
            "lines": [],
            "raw_text": raw_text,
            "confidence": "low",
            "error": "the model output was not a JSON object",
        }
    return _build_result(payload, raw_text)


def extract_invoice_lines(image_bytes: bytes, mime_type: str) -> dict[str, Any]:
    if not image_bytes:
        return {"lines": [], "raw_text": "", "confidence": "low", "error": "the image was empty"}
    normalized_mime = normalize_media_mime(mime_type)
    if normalized_mime not in ALLOWED_MEDIA_MIME_TYPES:
        return {
            "lines": [],
            "raw_text": "",
            "confidence": "low",
            "error": f"the image type {mime_type} is not supported",
        }
    try:
        provider = get_provider()
    except Exception as exc:
        logger.exception("vision provider is unavailable")
        return {"lines": [], "raw_text": "", "confidence": "low", "error": f"vision provider is unavailable: {exc}"}
    try:
        response = provider.complete_vision(
            system=SYSTEM_PROMPT,
            image_bytes=image_bytes,
            mime_type=normalized_mime,
            instruction=INSTRUCTION,
            max_tokens=MAX_TOKENS,
        )
    except Exception as exc:
        logger.exception("vision call failed")
        return {"lines": [], "raw_text": "", "confidence": "low", "error": f"the vision call failed: {exc}"}
    text = _collect_text(response)
    if not text.strip():
        return {"lines": [], "raw_text": "", "confidence": "low", "error": "the model returned no text"}
    return parse_model_output(text)
