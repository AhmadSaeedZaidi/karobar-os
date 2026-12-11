from __future__ import annotations

import pytest

from app.core.config import DEFAULT_SECRET_KEY, Settings


def test_local_environment_keeps_the_development_secret() -> None:
    settings = Settings(app_env="local", secret_key=DEFAULT_SECRET_KEY)

    assert settings.is_local is True
    assert settings.secret_key == DEFAULT_SECRET_KEY


def test_non_local_environment_refuses_the_development_secret() -> None:
    with pytest.raises(RuntimeError) as failure:
        Settings(app_env="production", secret_key=DEFAULT_SECRET_KEY)

    assert "SECRET_KEY" in str(failure.value)


def test_non_local_environment_accepts_a_unique_secret() -> None:
    settings = Settings(app_env="production", secret_key="a-unique-production-secret")

    assert settings.is_local is False
    assert settings.secret_key == "a-unique-production-secret"
