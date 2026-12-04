"""Single typed configuration, read from the repo-root ``.env`` and the process environment."""

from functools import lru_cache
from pathlib import Path
from typing import Literal

from pydantic import SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict


def _find_env_file() -> Path | None:
    """Locate the repository-root ``.env`` (the directory that holds ``pnpm-workspace.yaml``)."""
    for parent in Path(__file__).resolve().parents:
        if (parent / "pnpm-workspace.yaml").is_file():
            candidate = parent / ".env"
            return candidate if candidate.is_file() else None
    return None


class Settings(BaseSettings):
    """Every variable listed in ``.env.example`` that api/worker read."""

    model_config = SettingsConfigDict(
        env_file=_find_env_file(),
        env_file_encoding="utf-8",
        env_ignore_empty=True,
        extra="ignore",
    )

    # Shared
    app_env: str = "development"
    log_level: str = "INFO"

    # Supabase
    supabase_url: str = "http://127.0.0.1:54321"
    supabase_public_url: str = "http://127.0.0.1:54321"
    supabase_service_role_key: SecretStr = SecretStr("")
    supabase_jwt_secret: SecretStr | None = None
    supabase_jwt_audience: str = "authenticated"
    supabase_storage_bucket: str = "datasets"
    database_url: str = "postgresql+asyncpg://postgres:postgres@127.0.0.1:54322/postgres"

    # Security
    credentials_encryption_key: SecretStr | None = None

    # API
    api_host: str = "0.0.0.0"
    api_port: int = 8000
    api_cors_origins: str = "http://localhost:5173"
    api_rate_limit_per_minute: int = 120

    # Evidence: image data extraction. An OpenAI-compatible gateway (base URL + key) wins;
    # otherwise the Anthropic key selects Claude directly. With neither, extraction is off.
    image_extraction_base_url: str = ""
    image_extraction_api_key: SecretStr | None = None
    anthropic_api_key: SecretStr | None = None
    image_extraction_model: str = "claude-opus-5-5"

    # Risk model: the climate model is deployed outside the platform. With no URL the
    # simulated model answers instead (see docs/contracts/risk-model-api.md).
    risk_model_api_url: str = ""
    risk_model_api_key: SecretStr | None = None
    risk_model_timeout_seconds: float = 20
    risk_forecast_cache_seconds: int = 300

    # Worker / job queue
    job_queue_backend: Literal["celery", "inline"] = "celery"
    celery_broker_url: str = "redis://127.0.0.1:6379/0"
    celery_result_backend: str = "redis://127.0.0.1:6379/1"

    @property
    def cors_origins(self) -> list[str]:
        return [o.strip() for o in self.api_cors_origins.split(",") if o.strip()]


@lru_cache
def get_settings() -> Settings:
    return Settings()
