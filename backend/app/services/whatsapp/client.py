from __future__ import annotations

import logging
from dataclasses import dataclass
from typing import Any

import httpx

from app.core.config import get_settings

logger = logging.getLogger(__name__)

GRAPH_URL = "https://graph.facebook.com"


class WhatsAppApiError(RuntimeError):
    def __init__(self, status_code: int, detail: str) -> None:
        super().__init__(f"whatsapp api error {status_code}: {detail}")
        self.status_code = status_code
        self.detail = detail


@dataclass
class DownloadedMedia:
    content: bytes
    mime_type: str
    size_bytes: int


class WhatsAppClient:
    def __init__(
        self,
        phone_number_id: str,
        access_token: str,
        api_version: str | None = None,
        transport: httpx.Client | None = None,
    ) -> None:
        self.phone_number_id = phone_number_id
        self.access_token = access_token
        self.api_version = api_version or get_settings().whatsapp_api_version
        self.http = transport or httpx.Client(timeout=30.0)

    def _headers(self) -> dict[str, str]:
        return {"Authorization": f"Bearer {self.access_token}", "Content-Type": "application/json"}

    def _post(self, path: str, payload: dict[str, Any]) -> dict[str, Any]:
        url = f"{GRAPH_URL}/{self.api_version}{path}"
        response = self.http.post(url, json=payload, headers=self._headers())
        if response.status_code >= 400:
            raise WhatsAppApiError(response.status_code, response.text)
        return response.json()

    def send_text(self, to: str, text: str) -> dict[str, Any]:
        payload = {
            "messaging_product": "whatsapp",
            "recipient_type": "individual",
            "to": to,
            "type": "text",
            "text": {"preview_url": False, "body": text},
        }
        return self._post(f"/{self.phone_number_id}/messages", payload)

    def send_interactive_list(
        self,
        to: str,
        body_text: str,
        button_text: str,
        sections: list[dict[str, Any]],
    ) -> dict[str, Any]:
        payload = {
            "messaging_product": "whatsapp",
            "recipient_type": "individual",
            "to": to,
            "type": "interactive",
            "interactive": {
                "type": "list",
                "body": {"text": body_text},
                "action": {"button": button_text, "sections": sections},
            },
        }
        return self._post(f"/{self.phone_number_id}/messages", payload)

    def send_interactive_buttons(self, to: str, body_text: str, buttons: list[dict[str, Any]]) -> dict[str, Any]:
        payload = {
            "messaging_product": "whatsapp",
            "recipient_type": "individual",
            "to": to,
            "type": "interactive",
            "interactive": {"type": "button", "body": {"text": body_text}, "action": {"buttons": buttons}},
        }
        return self._post(f"/{self.phone_number_id}/messages", payload)

    def get_media_info(self, media_id: str) -> dict[str, Any]:
        url = f"{GRAPH_URL}/{self.api_version}/{media_id}"
        response = self.http.get(url, headers=self._headers())
        if response.status_code >= 400:
            raise WhatsAppApiError(response.status_code, response.text)
        return response.json()

    def download_media(self, media_id: str) -> DownloadedMedia:
        info = self.get_media_info(media_id)
        media_url = info.get("url")
        if not media_url:
            raise WhatsAppApiError(404, "media url missing from graph response")
        response = self.http.get(media_url, headers=self._headers())
        if response.status_code >= 400:
            raise WhatsAppApiError(response.status_code, response.text)
        content = response.content
        return DownloadedMedia(
            content=content,
            mime_type=response.headers.get("content-type", "application/octet-stream"),
            size_bytes=len(content),
        )
