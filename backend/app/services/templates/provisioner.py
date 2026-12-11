from __future__ import annotations

from dataclasses import dataclass

from sqlmodel import Session

from app.core.config import get_settings
from app.db.repositories import (
    agent_config_repo,
    business_repo,
    module_repo,
    record_repo,
)
from app.models import AgentConfig, Business, Module
from app.services.events import emit
from app.services.templates.base import TemplateSpec
from app.services.templates.registry import get_template


class TemplateNotFoundError(LookupError):
    pass


@dataclass
class ProvisionResult:
    business: Business
    modules: list[Module]
    agent: AgentConfig


def configured_model() -> str:
    settings = get_settings()
    if settings.llm_provider.lower() == "bedrock":
        return settings.bedrock_model_id
    return settings.minimax_model


def provision_business(session: Session, business: Business, template_key: str) -> ProvisionResult:
    template = get_template(template_key)
    if template is None:
        raise TemplateNotFoundError(template_key)
    module_repo.delete_for_business(session, business.id, commit=False)
    record_repo.delete_for_business(session, business.id, commit=False)
    modules: list[Module] = []
    for position, spec in enumerate(template.modules):
        module = module_repo.create(
            session,
            commit=False,
            business_id=business.id,
            key=spec.key,
            title=spec.title,
            kind=spec.kind,
            fields_json=spec.fields,
            config_json=spec.config,
            position=position,
        )
        modules.append(module)
        for record in spec.seed_records:
            record_repo.create(
                session,
                commit=False,
                business_id=business.id,
                module_key=spec.key,
                title=record.get("title", ""),
                status=record.get("status", "new"),
                data_json=record.get("data", {}),
            )
    agent = agent_config_repo.upsert(
        session,
        business.id,
        commit=False,
        system_prompt=template.system_prompt.format(business_name=business.name),
        tools_json=template.tools,
        model=configured_model(),
        settings_json={"provider": get_settings().llm_provider, "temperature": 0.2},
    )
    business_repo.update(session, business, commit=False, template_key=template.key, status="active")
    session.commit()
    emit(
        session,
        business.id,
        "business.provisioned",
        "system",
        f"{template.name} workspace is ready",
        template.tagline,
        {"template_key": template.key, "modules": [module.key for module in modules]},
    )
    return ProvisionResult(business=business, modules=modules, agent=agent)


def template_for_business(business: Business) -> TemplateSpec | None:
    return get_template(business.template_key or "")
