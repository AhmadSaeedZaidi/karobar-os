from __future__ import annotations

from fastapi.testclient import TestClient

from tests.conftest import onboard


def test_create_list_and_patch_records(client: TestClient) -> None:
    onboard(client, template_key="kiriana")
    created = client.post(
        "/api/v1/records",
        json={
            "module_key": "inventory",
            "title": "Tea 250g",
            "status": "in_stock",
            "data": {"sku": "KIR-2001", "name": "Tea 250g", "qty": 15, "unit": "packet", "price": 320},
        },
    )
    assert created.status_code == 201, created.text
    record = created.json()
    assert record["module_key"] == "inventory"
    assert record["data"]["qty"] == 15

    listed = client.get("/api/v1/records", params={"module": "inventory", "search": "tea"})
    assert listed.status_code == 200
    assert [item["id"] for item in listed.json()["records"]] == [record["id"]]

    patched = client.patch(f"/api/v1/records/{record['id']}", json={"status": "low", "data": {"qty": 4}})
    assert patched.status_code == 200, patched.text
    assert patched.json()["status"] == "low"
    assert patched.json()["data"]["qty"] == 4
    assert patched.json()["data"]["name"] == "Tea 250g"


def test_record_validation_rejects_missing_required_fields(client: TestClient) -> None:
    onboard(client, template_key="kiriana")
    response = client.post("/api/v1/records", json={"module_key": "inventory", "data": {"name": "No sku here"}})
    assert response.status_code == 422
    assert "sku" in response.json()["detail"]


def test_record_validation_rejects_unknown_option(client: TestClient) -> None:
    onboard(client, template_key="kiriana")
    response = client.post(
        "/api/v1/records",
        json={
            "module_key": "inventory",
            "data": {"sku": "KIR-3001", "name": "Salt 1kg", "qty": 5, "status": "not-a-status"},
        },
    )
    assert response.status_code == 422


def test_unknown_module_is_not_found(client: TestClient) -> None:
    onboard(client, template_key="kiriana")
    assert client.get("/api/v1/records", params={"module": "leads"}).status_code == 404
    response = client.post("/api/v1/records", json={"module_key": "leads", "data": {}})
    assert response.status_code == 404


def test_unknown_record_is_not_found(client: TestClient) -> None:
    onboard(client, template_key="kiriana")
    assert client.patch("/api/v1/records/999999", json={"title": "nope"}).status_code == 404


def test_records_require_authentication(client: TestClient) -> None:
    assert client.get("/api/v1/records", params={"module": "inventory"}).status_code == 401
