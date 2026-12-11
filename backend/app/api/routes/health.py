from __future__ import annotations

from fastapi import APIRouter
from sqlalchemy import text

from app import __version__
from app.api.deps import SessionDep
from app.api.schemas import HealthResponse

router = APIRouter(tags=["health"])


@router.get("/health", response_model=HealthResponse)
def health(session: SessionDep) -> HealthResponse:
    database = "ok"
    try:
        session.connection().execute(text("SELECT 1"))
    except Exception:
        database = "error"
    status_value = "ok" if database == "ok" else "degraded"
    return HealthResponse(status=status_value, version=__version__, database=database)
