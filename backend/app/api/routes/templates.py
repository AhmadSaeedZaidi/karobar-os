from __future__ import annotations

from fastapi import APIRouter, HTTPException, status

from app.api.deps import CurrentBusiness, SessionDep
from app.api.payloads import agent_payload, business_payload, module_payload
from app.api.schemas import (
    AgentOut,
    BusinessOut,
    ModuleOut,
    ProvisionResponse,
    TemplateOut,
    TemplateSelectRequest,
)
from app.db.repositories import record_repo
from app.services.templates import TemplateNotFoundError, list_templates, provision_business, template_payload

router = APIRouter(tags=["templates"])


@router.get("/templates", response_model=list[TemplateOut])
def get_templates() -> list[TemplateOut]:
    return [TemplateOut(**template_payload(template)) for template in list_templates()]


@router.post("/onboarding/template", response_model=ProvisionResponse)
def select_template(
    payload: TemplateSelectRequest,
    business: CurrentBusiness,
    session: SessionDep,
) -> ProvisionResponse:
    try:
        result = provision_business(session, business, payload.template_key)
    except TemplateNotFoundError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Unknown template") from exc
    counts: dict[str, int] = {}
    for record in record_repo.list_all(session, business.id):
        counts[record.module_key] = counts.get(record.module_key, 0) + 1
    return ProvisionResponse(
        business=BusinessOut(**business_payload(result.business)),
        modules=[ModuleOut(**module_payload(module, counts.get(module.key, 0))) for module in result.modules],
        agent=AgentOut(**agent_payload(result.agent)),
    )
