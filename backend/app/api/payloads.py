from __future__ import annotations

from typing import Any

from app.models import (
    AgentConfig,
    Approval,
    Business,
    Conversation,
    Event,
    MediaAsset,
    Message,
    Module,
    Record,
    User,
    WhatsappChannel,
)


def user_payload(user: User) -> dict[str, Any]:
    return {"id": user.id, "email": user.email, "full_name": user.full_name, "created_at": user.created_at}


def business_payload(business: Business) -> dict[str, Any]:
    return {
        "id": business.id,
        "name": business.name,
        "slug": business.slug,
        "template_key": business.template_key,
        "status": business.status,
        "created_at": business.created_at,
    }


def channel_payload(channel: WhatsappChannel | None) -> dict[str, Any] | None:
    if channel is None:
        return None
    return {
        "id": channel.id,
        "phone_number": channel.phone_number,
        "phone_number_id": channel.phone_number_id,
        "waba_id": channel.waba_id,
        "status": channel.status,
        "attached_at": channel.attached_at,
    }


def module_payload(module: Module, record_count: int = 0) -> dict[str, Any]:
    return {
        "id": module.id,
        "key": module.key,
        "title": module.title,
        "kind": module.kind,
        "fields": module.fields_json,
        "config": module.config_json,
        "position": module.position,
        "record_count": record_count,
    }


def agent_payload(agent: AgentConfig) -> dict[str, Any]:
    return {
        "id": agent.id,
        "model": agent.model,
        "tools": agent.tools_json,
        "system_prompt": agent.system_prompt,
    }


def record_payload(record: Record) -> dict[str, Any]:
    return {
        "id": record.id,
        "module_key": record.module_key,
        "title": record.title,
        "status": record.status,
        "data": record.data_json,
        "created_at": record.created_at,
        "updated_at": record.updated_at,
    }


def media_payload(asset: MediaAsset) -> dict[str, Any]:
    return {
        "id": asset.id,
        "mime_type": asset.mime_type,
        "size_bytes": asset.size_bytes,
        "extracted_text": asset.extracted_text,
        "structured_json": asset.structured_json,
    }


def message_payload(message: Message, media: MediaAsset | None = None) -> dict[str, Any]:
    return {
        "id": message.id,
        "direction": message.direction,
        "body": message.body,
        "message_type": message.message_type,
        "media_asset_id": message.media_asset_id,
        "media": media_payload(media) if media is not None else None,
        "created_at": message.created_at,
    }


def approval_payload(approval: Approval) -> dict[str, Any]:
    return {
        "id": approval.id,
        "kind": approval.kind,
        "title": approval.title,
        "summary": approval.summary,
        "payload": approval.payload_json,
        "status": approval.status,
        "decision_note": approval.decision_note,
        "result": approval.result_json,
        "decided_at": approval.decided_at,
        "created_at": approval.created_at,
    }


def event_payload(event: Event) -> dict[str, Any]:
    return {
        "id": event.id,
        "kind": event.kind,
        "actor": event.actor,
        "title": event.title,
        "detail": event.detail,
        "payload": event.payload_json,
        "created_at": event.created_at,
    }


def conversation_payload(
    conversation: Conversation,
    contact_name: str,
    wa_id: str,
    last_message: str,
) -> dict[str, Any]:
    return {
        "id": conversation.id,
        "contact_name": contact_name,
        "wa_id": wa_id,
        "status": conversation.status,
        "last_message_at": conversation.last_message_at,
        "last_message": last_message,
    }
