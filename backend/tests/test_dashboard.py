from __future__ import annotations

from fastapi.testclient import TestClient

from app.core.config import get_settings
from tests.conftest import onboard


def test_dashboard_state_reports_the_tenant_shape(client: TestClient) -> None:
    onboard(client, template_key="boutique")
    response = client.get("/api/v1/dashboard/state")
    assert response.status_code == 200, response.text
    state = response.json()
    assert state["business"]["template_key"] == "boutique"
    assert [module["key"] for module in state["modules"]] == ["orders", "tickets", "returns"]
    assert state["modules"][0]["record_count"] == 2
    assert state["stats"]["total_records"] == 4
    assert state["cursor"] > 0
    assert state["events"]


def test_dashboard_cursor_only_returns_newer_events(client: TestClient) -> None:
    onboard(client, template_key="kiriana")
    first = client.get("/api/v1/dashboard/state", params={"since": 0}).json()
    cursor = first["cursor"]
    assert cursor == max(event["id"] for event in first["events"])

    second = client.get("/api/v1/dashboard/state", params={"since": cursor}).json()
    assert second["events"] == []
    assert second["cursor"] == cursor

    client.post(
        "/api/v1/records",
        json={"module_key": "inventory", "data": {"sku": "KIR-9", "name": "Salt", "qty": 2}},
    )
    third = client.get("/api/v1/dashboard/state", params={"since": cursor}).json()
    assert third["events"]
    assert third["cursor"] > cursor


def test_dashboard_state_requires_authentication(client: TestClient) -> None:
    assert client.get("/api/v1/dashboard/state").status_code == 401


def test_dashboard_state_reports_whether_the_simulator_is_enabled(client: TestClient, monkeypatch) -> None:
    onboard(client, template_key="kiriana")
    assert client.get("/api/v1/dashboard/state").json()["simulator_enabled"] is True
    monkeypatch.setattr(get_settings(), "demo_simulator_enabled", False)
    assert client.get("/api/v1/dashboard/state").json()["simulator_enabled"] is False
