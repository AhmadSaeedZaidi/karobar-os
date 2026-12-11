from __future__ import annotations

from functools import lru_cache
from pathlib import Path

from pydantic import model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

BACKEND_ROOT = Path(__file__).resolve().parents[2]

DEFAULT_SECRET_KEY = "karobar-development-secret-key"
MEDIA_MAX_BYTES = 8 * 1024 * 1024
ALLOWED_MEDIA_MIME_TYPES = frozenset({"image/jpeg", "image/png", "image/webp"})


def normalize_media_mime(mime_type: str | None) -> str:
    return (mime_type or "").split(";")[0].strip().lower()


def detect_image_mime(content: bytes) -> str | None:
    if content.startswith(b"\xff\xd8\xff"):
        return "image/jpeg"
    if content.startswith(b"\x89PNG\r\n\x1a\n"):
        return "image/png"
    if len(content) >= 12 and content[:4] == b"RIFF" and content[8:12] == b"WEBP":
        return "image/webp"
    return None


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    app_env: str = "local"
    secret_key: str = DEFAULT_SECRET_KEY
    database_url: str = "sqlite:///./karobar.db"
    llm_provider: str = "minimax"
    minimax_api_key: str = ""
    minimax_base_url: str = "https://api.minimax.io/anthropic"
    minimax_model: str = "MiniMax-M4"
    bedrock_model_id: str = "anthropic.claude-3-5-sonnet-20241022-v2:0"
    aws_region: str = "eu-north-1"
    s3_bucket: str = ""
    media_dir: str = str(BACKEND_ROOT / "media")
    public_base_url: str = ""
    whatsapp_api_version: str = "v21.0"
    whatsapp_verify_token: str = "karobar-verify-token"
    whatsapp_app_secret: str = ""
    demo_whatsapp_phone_number: str = ""
    demo_whatsapp_phone_number_id: str = ""
    demo_whatsapp_access_token: str = ""
    live_whatsapp_phone_number: str = ""
    live_whatsapp_phone_number_id: str = ""
    live_whatsapp_access_token: str = ""
    live_whatsapp_waba_id: str = ""
    live_whatsapp_attach_open: bool = False
    demo_simulator_enabled: bool = True
    approval_stock_threshold: int = 25

    @model_validator(mode="after")
    def _require_secret_key_outside_local(self) -> Settings:
        if not self.is_local and self.secret_key == DEFAULT_SECRET_KEY:
            raise RuntimeError(
                "SECRET_KEY still holds the development default. "
                "Set a unique SECRET_KEY before starting outside APP_ENV=local."
            )
        return self

    @property
    def is_local(self) -> bool:
        return self.app_env.strip().lower() == "local"

    @property
    def static_dir(self) -> Path:
        return BACKEND_ROOT / "app" / "static"

    @property
    def media_path(self) -> Path:
        return Path(self.media_dir)


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    return Settings()


def reset_settings_cache() -> None:
    get_settings.cache_clear()
