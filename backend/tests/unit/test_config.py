from __future__ import annotations

import pytest

from backend.app.config import Settings


def test_default_app_env_is_development() -> None:
    settings = Settings()
    assert settings.app_env == "development"
    assert settings.llm_enabled is False
    assert settings.llm_allow_real_student_data is False


@pytest.mark.parametrize("env", ["development", "demo", "production"])
def test_valid_app_envs_accepted(env: str) -> None:
    settings = Settings(app_env=env)  # type: ignore[arg-type]
    assert settings.app_env == env


def test_production_rejects_real_student_data_llm_flag() -> None:
    with pytest.raises(ValueError, match="APP_ENV=production"):
        Settings(app_env="production", llm_allow_real_student_data=True)
