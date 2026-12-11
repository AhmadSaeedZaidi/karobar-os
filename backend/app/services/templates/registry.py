from __future__ import annotations

from typing import Any

from app.services.templates.base import TemplateSpec
from app.services.templates.boutique import BOUTIQUE
from app.services.templates.clinic import CLINIC
from app.services.templates.kiriana import KIRIANA
from app.services.templates.services import SERVICES

TEMPLATES: dict[str, TemplateSpec] = {
    KIRIANA.key: KIRIANA,
    CLINIC.key: CLINIC,
    BOUTIQUE.key: BOUTIQUE,
    SERVICES.key: SERVICES,
}


def list_templates() -> list[TemplateSpec]:
    return list(TEMPLATES.values())


def get_template(key: str) -> TemplateSpec | None:
    return TEMPLATES.get((key or "").strip().lower())


def module_payload(spec: Any) -> dict[str, Any]:
    return {
        "key": spec.key,
        "title": spec.title,
        "kind": spec.kind,
        "fields": spec.fields,
        "config": spec.config,
        "seed_records": spec.seed_records,
    }


def template_payload(template: TemplateSpec) -> dict[str, Any]:
    return {
        "key": template.key,
        "name": template.name,
        "tagline": template.tagline,
        "description": template.description,
        "tracks": template.tracks,
        "modules": [module_payload(spec) for spec in template.modules],
        "tools": template.tools,
        "sample_messages": template.sample_messages,
    }
