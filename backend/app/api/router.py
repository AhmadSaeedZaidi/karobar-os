from __future__ import annotations

from fastapi import APIRouter

from app.api.routes import (
    approvals,
    auth,
    conversations,
    dashboard,
    health,
    media,
    onboarding,
    records,
    simulator,
    templates,
    whatsapp,
)

api_router = APIRouter()
api_router.include_router(health.router)
api_router.include_router(auth.router)
api_router.include_router(onboarding.router)
api_router.include_router(templates.router)
api_router.include_router(dashboard.router)
api_router.include_router(records.router)
api_router.include_router(conversations.router)
api_router.include_router(approvals.router)
api_router.include_router(simulator.router)
api_router.include_router(media.router)
api_router.include_router(whatsapp.router)
