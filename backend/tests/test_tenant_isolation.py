from __future__ import annotations

from fastapi.testclient import TestClient
from sqlmodel import Session, select

from app.db.repositories import approval_repo
from app.models import MediaAsset
from tests.conftest import business_id, onboard

IMAGE_BYTES = b"\x89PNG\r\n\x1a\n" + b"demo-image-bytes"


def test_two_businesses_never_see_each_other(app) -> None:
    with TestClient(app) as client_a, TestClient(app) as client_b:
        onboard(client_a, template_key="kiriana", email="a@example.com", business_name="Business A")
        onboard(client_b, template_key="clinic", email="b@example.com", business_name="Business B")

        created = client_a.post(
            "/api/v1/records",
            json={"module_key": "inventory", "data": {"sku": "A-1", "name": "Item of A", "qty": 3}},
        )
        assert created.status_code == 201, created.text
        record_id = created.json()["id"]

        assert client_b.get("/api/v1/records", params={"module": "inventory"}).status_code == 404
        assert client_b.patch(f"/api/v1/records/{record_id}", json={"title": "stolen"}).status_code == 404

        state_b = client_b.get("/api/v1/dashboard/state").json()
        module_keys = [module["key"] for module in state_b["modules"]]
        assert module_keys == ["appointments", "staff", "reminders"]
        assert state_b["stats"]["total_records"] == 5

        state_a = client_a.get("/api/v1/dashboard/state").json()
        assert state_a["stats"]["total_records"] == 8


def test_conversations_are_scoped_to_the_business(app) -> None:
    with TestClient(app) as client_a, TestClient(app) as client_b:
        onboard(client_a, template_key="kiriana", email="a@example.com", business_name="Business A")
        onboard(client_b, template_key="kiriana", email="b@example.com", business_name="Business B")

        simulated = client_a.post(
            "/api/v1/simulator/message",
            json={"from_name": "Customer A", "from_phone": "0000000000", "text": "Do you have rice?"},
        )
        assert simulated.status_code == 200, simulated.text
        conversation_id = client_a.get("/api/v1/dashboard/state").json()["conversations"][0]["id"]

        assert client_a.get(f"/api/v1/conversations/{conversation_id}/messages").status_code == 200
        assert client_b.get(f"/api/v1/conversations/{conversation_id}/messages").status_code == 404
        assert client_b.get("/api/v1/dashboard/state").json()["conversations"] == []


def test_media_assets_are_scoped_to_the_business(app, engine) -> None:
    with TestClient(app) as client_a, TestClient(app) as client_b:
        onboard(client_a, template_key="kiriana", email="a@example.com", business_name="Business A")
        onboard(client_b, template_key="kiriana", email="b@example.com", business_name="Business B")

        upload = client_a.post(
            "/api/v1/simulator/media",
            files={"file": ("shelf.png", IMAGE_BYTES, "image/png")},
            data={"from_name": "Customer A", "from_phone": "0000000000", "caption": "This is my shelf"},
        )
        assert upload.status_code == 200, upload.text

        with Session(engine) as session:
            assets = list(session.exec(select(MediaAsset)).all())
        assert len(assets) == 1
        media_id = assets[0].id

        assert client_a.get(f"/api/v1/media/{media_id}").status_code == 200
        assert client_b.get(f"/api/v1/media/{media_id}").status_code == 404


def test_approvals_cannot_be_decided_by_another_business(app, engine) -> None:
    with TestClient(app) as client_a, TestClient(app) as client_b:
        onboard(client_a, template_key="kiriana", email="a@example.com", business_name="Business A")
        onboard(client_b, template_key="kiriana", email="b@example.com", business_name="Business B")

        owner_business = business_id(client_a)
        with Session(engine) as session:
            approval = approval_repo.create(
                session,
                business_id=owner_business,
                kind="stock_adjustment",
                title="Raise rice stock by 50",
                summary="Demo approval",
                payload_json={"sku": "KIR-1001"},
            )
            approval_id = approval.id

        assert client_a.get("/api/v1/dashboard/state").json()["approvals"]
        assert client_b.post(f"/api/v1/approvals/{approval_id}/decide", json={"decision": "approve"}).status_code == 404
        assert client_b.get("/api/v1/dashboard/state").json()["approvals"] == []
