from __future__ import annotations

import os
import shutil
import tempfile
from collections.abc import Iterator

os.environ.setdefault("APP_ENV", "local")
os.environ.setdefault("SECRET_KEY", "karobar-test-secret-key")
os.environ.setdefault("WHATSAPP_VERIFY_TOKEN", "karobar-test-verify-token")
os.environ.setdefault("WHATSAPP_APP_SECRET", "karobar-test-app-secret")
os.environ.setdefault("DEMO_SIMULATOR_ENABLED", "true")
os.environ.setdefault("MEDIA_DIR", tempfile.mkdtemp(prefix="karobar-test-media-"))
os.environ.setdefault("DATABASE_URL", "sqlite:///./karobar-test.db")

import pytest
from fastapi.testclient import TestClient
from sqlmodel import Session, SQLModel, create_engine

from app.db.session import set_engine
from app.main import create_app

PASSWORD = "test-password-123"


@pytest.fixture()
def engine():
    workspace = tempfile.mkdtemp(prefix="karobar-test-db-")
    database = create_engine(
        f"sqlite:///{workspace}/karobar.db",
        connect_args={"check_same_thread": False},
    )
    SQLModel.metadata.create_all(database)
    set_engine(database)
    yield database
    set_engine(None)
    shutil.rmtree(workspace, ignore_errors=True)


@pytest.fixture()
def app(engine):
    return create_app()


@pytest.fixture()
def client(app) -> Iterator[TestClient]:
    with TestClient(app) as test_client:
        yield test_client


@pytest.fixture()
def session(engine) -> Iterator[Session]:
    with Session(engine) as database_session:
        yield database_session


def register(client: TestClient, email: str = "owner@example.com", business_name: str = "Demo Kiriana") -> dict:
    response = client.post(
        "/api/v1/auth/signup",
        json={
            "email": email,
            "password": PASSWORD,
            "full_name": "Demo Owner",
            "business_name": business_name,
        },
    )
    assert response.status_code == 201, response.text
    return response.json()


def onboard(
    client: TestClient,
    template_key: str = "kiriana",
    email: str = "owner@example.com",
    business_name: str = "Demo Kiriana",
) -> dict:
    payload = register(client, email=email, business_name=business_name)
    response = client.post("/api/v1/onboarding/template", json={"template_key": template_key})
    assert response.status_code == 200, response.text
    payload["provision"] = response.json()
    return payload


def business_id(client: TestClient) -> int:
    response = client.get("/api/v1/auth/me")
    assert response.status_code == 200, response.text
    return int(response.json()["business"]["id"])
