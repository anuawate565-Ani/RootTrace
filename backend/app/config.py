from __future__ import annotations

import json
from pathlib import Path
from typing import Literal

from pydantic import model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

AppEnv = Literal["development", "demo", "production"]

_REPO_ROOT = Path(__file__).resolve().parents[2]


def _default_content_version() -> str:
    version_file = _REPO_ROOT / "content" / "version.json"
    if version_file.is_file():
        try:
            data = json.loads(version_file.read_text(encoding="utf-8"))
            if isinstance(data, dict):
                version = data.get("content_version")
                if isinstance(version, str):
                    return version
        except (OSError, json.JSONDecodeError):
            pass
    return "2026.12-draft"


class Settings(BaseSettings):
    """Application configuration loaded from environment variables."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    app_env: AppEnv = "development"
    app_version: str = "0.1.0"
    log_level: str = "INFO"
    content_version: str = _default_content_version()

    llm_enabled: bool = False
    llm_allow_real_student_data: bool = False
    llm_timeout_s: float = 8.0
    gemini_api_key: str | None = None
    gemini_model: str = ""

    frontend_dist_dir: Path = _REPO_ROOT / "frontend" / "dist"
    content_dir: Path = _REPO_ROOT / "content"
    reviews_dir: Path = _REPO_ROOT / "docs" / "REVIEWS"
    catalog_dir: Path = _REPO_ROOT / "content" / "catalog"

    database_url: str = f"sqlite:///{(_REPO_ROOT / 'data' / 'roottrace.db').as_posix()}"
    auth_secret_key: str = ""
    auth_token_ttl_minutes: int = 720
    allowed_origins: str = ""
    seed_demo_data: bool = True
    auto_create_schema: bool = True
    max_body_bytes: int = 16384

    @model_validator(mode="after")
    def validate_production_llm_gate(self) -> Settings:
        """Refuse real student data transmission to LLM in production."""
        if self.app_env == "production" and self.llm_allow_real_student_data:
            raise ValueError(
                "LLM_ALLOW_REAL_STUDENT_DATA=true is forbidden when APP_ENV=production."
            )
        return self
