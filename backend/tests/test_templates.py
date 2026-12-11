from __future__ import annotations

from fastapi.testclient import TestClient

from tests.conftest import onboard, register


def test_templates_list_exposes_four_ready_made_options(client: TestClient) -> None:
    response = client.get("/api/v1/templates")
    assert response.status_code == 200, response.text
    templates = response.json()
    assert len(templates) == 4
    keys = [template["key"] for template in templates]
    assert keys == ["kiriana", "clinic", "boutique", "services"]
    for template in templates:
        assert template["name"]
        assert template["tagline"]
        assert template["description"]
        assert template["tracks"]
        assert template["modules"]
        assert template["tools"]
        assert len(template["sample_messages"]) == 3
        for module in template["modules"]:
            assert module["fields"]
            assert module["config"]["demo_data"] is True
            assert module["seed_records"]
            for record in module["seed_records"]:
                assert record["data"]["demo_data"] is True


def test_provisioning_writes_modules_records_and_agent(client: TestClient) -> None:
    payload = onboard(client, template_key="kiriana")
    business = payload["provision"]["business"]
    assert business["status"] == "active"
    assert business["template_key"] == "kiriana"
    module_keys = [module["key"] for module in payload["provision"]["modules"]]
    assert module_keys == ["inventory", "orders", "receipts", "supplier_reorders"]
    agent = payload["provision"]["agent"]
    assert agent["tools"]
    assert agent["system_prompt"]
    assert "demo kiriana" in agent["system_prompt"].lower()


def test_provisioned_seed_records_are_labelled_as_demo_data(client: TestClient) -> None:
    onboard(client, template_key="clinic")
    response = client.get("/api/v1/records", params={"module": "appointments"})
    assert response.status_code == 200, response.text
    records = response.json()["records"]
    assert records
    for record in records:
        assert record["data"]["demo_data"] is True
        assert "demo" in record["title"].lower()


def test_unknown_template_is_rejected(client: TestClient) -> None:
    register(client)
    response = client.post("/api/v1/onboarding/template", json={"template_key": "does-not-exist"})
    assert response.status_code == 404
