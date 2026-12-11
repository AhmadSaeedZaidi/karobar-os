from __future__ import annotations

from fastapi import APIRouter, HTTPException, Response, status

from app.api.deps import CurrentBusiness, SessionDep
from app.db.repositories import media_repo
from app.services.storage import get_storage

router = APIRouter(tags=["media"])


@router.get("/media/{media_id}")
def stream_media(media_id: int, business: CurrentBusiness, session: SessionDep) -> Response:
    asset = media_repo.get(session, business.id, media_id)
    if asset is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Media not found")
    try:
        content = get_storage().get(asset.storage_key)
    except FileNotFoundError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Media file is missing") from exc
    return Response(
        content=content,
        media_type=asset.mime_type,
        headers={"Content-Disposition": f'inline; filename="karobar-{asset.id}"'},
    )
