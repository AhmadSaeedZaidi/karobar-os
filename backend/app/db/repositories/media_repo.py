from __future__ import annotations

from typing import Any

from sqlmodel import Session

from app.models import MediaAsset


def create(session: Session, *, commit: bool = True, **fields: Any) -> MediaAsset:
    asset = MediaAsset(**fields)
    session.add(asset)
    session.flush()
    session.refresh(asset)
    if commit:
        session.commit()
    return asset


def get(session: Session, business_id: int, media_id: int) -> MediaAsset | None:
    asset = session.get(MediaAsset, media_id)
    if asset is None or asset.business_id != business_id:
        return None
    return asset
