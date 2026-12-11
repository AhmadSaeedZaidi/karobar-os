from __future__ import annotations

from botocore.exceptions import ClientError
from fastapi import APIRouter, HTTPException, Response, status

from app.api.deps import CurrentBusiness, SessionDep
from app.core.config import ALLOWED_MEDIA_MIME_TYPES, normalize_media_mime
from app.db.repositories import media_repo
from app.services.storage import get_storage

router = APIRouter(tags=["media"])

MISSING_OBJECT_CODES = {"NoSuchKey", "NoSuchBucket", "404"}
FORBIDDEN_CODES = {"AccessDenied", "403"}


def storage_failure(exc: ClientError) -> HTTPException:
    response = exc.response if isinstance(exc.response, dict) else {}
    error = response.get("Error") if isinstance(response.get("Error"), dict) else {}
    metadata = response.get("ResponseMetadata") if isinstance(response.get("ResponseMetadata"), dict) else {}
    code = str(error.get("Code", ""))
    http_status = metadata.get("HTTPStatusCode")
    if code in MISSING_OBJECT_CODES or http_status == 404:
        return HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Media file is missing")
    if code in FORBIDDEN_CODES or http_status == 403:
        return HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Media file could not be read")
    return HTTPException(status_code=status.HTTP_502_BAD_GATEWAY, detail="Media storage is unavailable")


@router.get("/media/{media_id}")
def stream_media(media_id: int, business: CurrentBusiness, session: SessionDep) -> Response:
    asset = media_repo.get(session, business.id, media_id)
    if asset is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Media not found")
    mime_type = normalize_media_mime(asset.mime_type)
    if mime_type not in ALLOWED_MEDIA_MIME_TYPES:
        raise HTTPException(
            status_code=status.HTTP_415_UNSUPPORTED_MEDIA_TYPE,
            detail="Only JPEG, PNG and WebP images can be shown",
        )
    try:
        content = get_storage().get(asset.storage_key)
    except FileNotFoundError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Media file is missing") from exc
    except ClientError as exc:
        raise storage_failure(exc) from exc
    return Response(
        content=content,
        media_type=mime_type,
        headers={
            "Content-Disposition": f'inline; filename="karobar-{asset.id}"',
            "X-Content-Type-Options": "nosniff",
        },
    )
