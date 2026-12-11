from __future__ import annotations

from typing import Any

from fastapi import APIRouter, HTTPException, Query, status

from app.api.deps import CurrentBusiness, SessionDep
from app.api.payloads import record_payload
from app.api.schemas import CreateRecordRequest, RecordOut, RecordsResponse, UpdateRecordRequest
from app.db.repositories import module_repo, record_repo
from app.models import Module
from app.services.events import emit

router = APIRouter(tags=["records"])

MAX_LIMIT = 200


def validate_data(fields: list[dict[str, Any]], data: dict[str, Any]) -> list[str]:
    problems: list[str] = []
    for definition in fields:
        key = str(definition.get("key") or "")
        if not key:
            continue
        value = data.get(key)
        if definition.get("required") and (value is None or str(value).strip() == ""):
            problems.append(f"{key} is required")
            continue
        options = definition.get("options")
        if options and value is not None and str(value) not in [str(option) for option in options]:
            problems.append(f"{key} must be one of: {', '.join(str(option) for option in options)}")
    return problems


def default_status(module: Module) -> str:
    status_field = module.config_json.get("status_field")
    for definition in module.fields_json:
        if definition.get("key") == status_field and definition.get("options"):
            return str(definition["options"][0])
    return "new"


@router.get("/records", response_model=RecordsResponse)
def list_records(
    business: CurrentBusiness,
    session: SessionDep,
    module: str = Query(..., min_length=1),
    status_filter: str | None = Query(None, alias="status"),
    search: str | None = Query(None),
    limit: int = Query(50, ge=1, le=MAX_LIMIT),
) -> RecordsResponse:
    if module_repo.get(session, business.id, module) is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Module not found")
    records = record_repo.list(session, business.id, module, status_filter, search, limit)
    return RecordsResponse(records=[RecordOut(**record_payload(record)) for record in records])


@router.post("/records", response_model=RecordOut, status_code=status.HTTP_201_CREATED)
def create_record(
    payload: CreateRecordRequest,
    business: CurrentBusiness,
    session: SessionDep,
) -> RecordOut:
    module = module_repo.get(session, business.id, payload.module_key)
    if module is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Module not found")
    data = dict(payload.data)
    problems = validate_data(module.fields_json, data)
    if problems:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail="; ".join(problems))
    title = (payload.title or "").strip()
    if not title:
        primary = str(module.config_json.get("primary_field") or "")
        title = str(data.get(primary) or f"{module.title} record")
    record = record_repo.create(
        session,
        business_id=business.id,
        module_key=module.key,
        title=title,
        status=(payload.status or default_status(module)).strip(),
        data_json=data,
    )
    emit(
        session,
        business.id,
        "record.created",
        "owner",
        f"Added {record.title}",
        f"New record in {module.title}",
        {"record_id": record.id, "module_key": module.key},
    )
    return RecordOut(**record_payload(record))


@router.patch("/records/{record_id}", response_model=RecordOut)
def update_record(
    record_id: int,
    payload: UpdateRecordRequest,
    business: CurrentBusiness,
    session: SessionDep,
) -> RecordOut:
    record = record_repo.get(session, business.id, record_id)
    if record is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Record not found")
    module = module_repo.get(session, business.id, record.module_key)
    if module is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Module not found")
    data = dict(record.data_json)
    if payload.data is not None:
        data.update(payload.data)
    problems = validate_data(module.fields_json, data)
    if problems:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail="; ".join(problems))
    fields: dict[str, Any] = {"data_json": data}
    if payload.title is not None:
        fields["title"] = payload.title.strip()
    if payload.status is not None:
        fields["status"] = payload.status.strip()
    updated = record_repo.update(session, record, **fields)
    emit(
        session,
        business.id,
        "record.updated",
        "owner",
        f"Updated {updated.title}",
        f"Changed record in {module.title}",
        {"record_id": updated.id, "module_key": module.key},
    )
    return RecordOut(**record_payload(updated))
