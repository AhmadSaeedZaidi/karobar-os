from __future__ import annotations

from functools import lru_cache

from app.core.config import get_settings
from app.services.storage.base import Storage
from app.services.storage.local import LocalStorage, safe_key
from app.services.storage.s3 import S3Storage


@lru_cache(maxsize=1)
def get_storage() -> Storage:
    settings = get_settings()
    if settings.s3_bucket:
        return S3Storage(settings.s3_bucket, region_name=settings.aws_region)
    return LocalStorage(settings.media_path)


def reset_storage_cache() -> None:
    get_storage.cache_clear()


__all__ = ["LocalStorage", "S3Storage", "Storage", "get_storage", "reset_storage_cache", "safe_key"]
