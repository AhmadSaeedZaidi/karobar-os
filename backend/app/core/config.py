from __future__ import annotations

from functools import lru_cache
from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict

BACKEND_ROOT = Path(__file__).resolve().parents[2]


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    app_env: str = "local"
    secret_key: str = "karobar-development-secret-key"
    database_url: str = "sqlite:///./karobar.db"
    llm_provider: str = "minimax"
    minimax_api_key: str = ""
    minimax_base_url: str = "https://api.minimax.io/anthropic"
    minimax_model: str = "MiniMax-M4"
    bedrock_model_id: str = "anthropic.claude-3-5-sonnet-20241022-v2:0"
    aws_region: str = "ap-south-1"
    s3_bucket: str = ""
    media_dir: str = str(BACKEND_ROOT / "media")
    whatsapp_api_version: str = "v21.0"
    whatsapp_verify_token: str = "karobar-verify-token"
    whatsapp_app_secret: str = ""
    demo_whatsapp_phone_number: str = ""
    demo_whatsapp_phone_number_id: str = ""
    demo_whatsapp_access_token: str = ""
    demo_simulator_enabled: bool = True
    approval_stock_threshold: int = 25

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
