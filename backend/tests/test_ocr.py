from __future__ import annotations

import json
from typing import Any

import pytest

from app.services.ocr import extractor


class FakeResponse:
    def __init__(self, text: str) -> None:
        self.content = [{"type": "text", "text": text}]


class FakeProvider:
    def __init__(self, text: str) -> None:
        self.text = text
        self.calls: list[dict[str, Any]] = []

    def complete_vision(
        self,
        system: str,
        image_bytes: bytes,
        mime_type: str,
        instruction: str,
        max_tokens: int,
    ) -> FakeResponse:
        self.calls.append(
            {
                "system": system,
                "image_bytes": image_bytes,
                "mime_type": mime_type,
                "instruction": instruction,
                "max_tokens": max_tokens,
            }
        )
        return FakeResponse(self.text)


def install_provider(monkeypatch: pytest.MonkeyPatch, text: str) -> FakeProvider:
    provider = FakeProvider(text)
    monkeypatch.setattr(extractor, "get_provider", lambda: provider)
    return provider


def test_extracts_lines_from_clean_json_response(monkeypatch: pytest.MonkeyPatch) -> None:
    payload = {
        "lines": [
            {"item": "Basmati Rice 5kg", "qty": 12, "unit": "bag", "rate": 1850},
            {"item": "Cooking Oil 3L", "qty": 6, "unit": "bottle", "rate": 1120},
        ],
        "raw_text": "Al-Noor Traders (demo supplier)",
    }
    provider = install_provider(monkeypatch, json.dumps(payload))

    result = extractor.extract_invoice_lines(b"image-bytes", "image/jpeg")

    assert result["confidence"] == "high"
    assert result["lines"] == [
        {"item": "Basmati Rice 5kg", "qty": 12.0, "unit": "bag", "rate": 1850.0},
        {"item": "Cooking Oil 3L", "qty": 6.0, "unit": "bottle", "rate": 1120.0},
    ]
    assert result["raw_text"] == "Al-Noor Traders (demo supplier)"
    assert "error" not in result
    call = provider.calls[0]
    assert call["image_bytes"] == b"image-bytes"
    assert call["mime_type"] == "image/jpeg"
    assert "JSON" in call["instruction"]
    assert "Urdu" in call["instruction"]


def test_extracts_lines_from_fenced_json_response(monkeypatch: pytest.MonkeyPatch) -> None:
    payload = {
        "lines": [{"item": "White Sugar 1kg", "qty": 40, "unit": "kg", "rate": 150}],
        "raw_text": "Sugar",
    }
    install_provider(monkeypatch, f"```json\n{json.dumps(payload)}\n```")

    result = extractor.extract_invoice_lines(b"image-bytes", "image/jpeg")

    assert result["confidence"] == "high"
    assert len(result["lines"]) == 1
    assert result["lines"][0]["item"] == "White Sugar 1kg"


def test_tolerates_trailing_commas_and_surrounding_prose(monkeypatch: pytest.MonkeyPatch) -> None:
    text = (
        "Here is what I read:\n"
        '{"lines": [{"item": "Atta 5kg", "qty": 3, "unit": "bag", "rate": 950},], "raw_text": "Atta"}\n'
        "Hope this helps."
    )
    install_provider(monkeypatch, text)

    result = extractor.extract_invoice_lines(b"image-bytes", "image/jpeg")

    assert len(result["lines"]) == 1
    assert result["lines"][0]["item"] == "Atta 5kg"


def test_returns_structured_error_for_malformed_response(monkeypatch: pytest.MonkeyPatch) -> None:
    install_provider(monkeypatch, "I can not read this invoice, sorry.")

    result = extractor.extract_invoice_lines(b"image-bytes", "image/jpeg")

    assert result["lines"] == []
    assert result["confidence"] == "low"
    assert result["error"]
    assert result["raw_text"] == "I can not read this invoice, sorry."


def test_ignores_rows_without_a_positive_quantity(monkeypatch: pytest.MonkeyPatch) -> None:
    payload = {
        "lines": [
            {"item": "Cooking Oil 3L", "qty": 0, "unit": "bottle", "rate": 1120},
            {"item": "White Sugar 1kg", "qty": 40, "unit": "kg", "rate": 150},
        ],
        "raw_text": "Delivery note",
    }
    install_provider(monkeypatch, json.dumps(payload))

    result = extractor.extract_invoice_lines(b"image-bytes", "image/jpeg")

    assert len(result["lines"]) == 1
    assert result["lines"][0]["item"] == "White Sugar 1kg"
    assert result["confidence"] == "medium"


def test_caps_the_number_of_returned_lines(monkeypatch: pytest.MonkeyPatch) -> None:
    payload = {
        "lines": [{"item": f"Item {index}", "qty": 1, "unit": "piece", "rate": 10} for index in range(90)],
        "raw_text": "long invoice",
    }
    install_provider(monkeypatch, json.dumps(payload))

    result = extractor.extract_invoice_lines(b"image-bytes", "image/jpeg")

    assert len(result["lines"]) == extractor.MAX_LINES


def test_refuses_an_unsupported_image_type(monkeypatch: pytest.MonkeyPatch) -> None:
    provider = install_provider(monkeypatch, json.dumps({"lines": []}))

    result = extractor.extract_invoice_lines(b"image-bytes", "text/html")

    assert result["lines"] == []
    assert result["confidence"] == "low"
    assert result["error"]
    assert provider.calls == []


def test_accepts_every_allowed_image_type(monkeypatch: pytest.MonkeyPatch) -> None:
    payload = {"lines": [{"item": "Atta 5kg", "qty": 3, "unit": "bag", "rate": 950}]}
    for mime_type in ("image/jpeg", "image/png", "image/webp"):
        provider = install_provider(monkeypatch, json.dumps(payload))

        result = extractor.extract_invoice_lines(b"image-bytes", mime_type)

        assert len(result["lines"]) == 1
        assert provider.calls[0]["mime_type"] == mime_type


def test_reports_an_error_when_the_provider_fails(monkeypatch: pytest.MonkeyPatch) -> None:
    def broken_provider() -> FakeProvider:
        raise RuntimeError("provider is down")

    monkeypatch.setattr(extractor, "get_provider", broken_provider)

    result = extractor.extract_invoice_lines(b"image-bytes", "image/jpeg")

    assert result["lines"] == []
    assert result["confidence"] == "low"
    assert "provider is down" in result["error"]
