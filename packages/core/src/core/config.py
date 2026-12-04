"""Single typed configuration, read from the repo-root ``.env`` and the process environment."""

from functools import lru_cache
from pathlib import Path
from typing import Literal

from pydantic import SecretStr, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


def _repo_root() -> Path | None:
    """The directory that holds ``pnpm-workspace.yaml``."""
    for parent in Path(__file__).resolve().parents:
        if (parent / "pnpm-workspace.yaml").is_file():
            return parent
    return None


def _find_env_file() -> Path | None:
    """Locate the repository-root ``.env``."""
    root = _repo_root()
    if root is None:
        return None
    candidate = root / ".env"
    return candidate if candidate.is_file() else None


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

    # Where the API reads the portfolio and the provision forecast: the tables that
    # `pnpm portfolio:load-db` fills ("database") or the files the worker writes ("files").
    # Database reads are kept in memory for data_cache_seconds.
    data_source: Literal["database", "files"] = "database"
    data_cache_seconds: int = 300

    # Credit risk: what the worker writes and the API reads (relative to the repository root)
    credit_risk_predictions_dir: str = "data/predictions/provisiones"
    credit_risk_models_dir: str = "data/models/arrears"
    risk_forecast_models_dir: str = "data/models/risk_forecast"

    # Portfolio shown in the web: the latest synthetic portfolio under this folder, joined
    # with the latest provision forecast. Managers (admin) see the zone; other roles see
    # the demo advisor.
    portfolio_dir: str = "data/synthetic/cartera"
    portfolio_zone_name: str = "Zona Norte"
    portfolio_zone_departments: str = "LA LIBERTAD,LAMBAYEQUE"
    portfolio_manager_name: str = "Lucía Vásquez"
    portfolio_demo_advisor_id: str = "AS-1301-01"

    @field_validator("database_url")
    @classmethod
    def _async_driver(cls, value: str) -> str:
        """``postgresql://...`` (how Supabase shows it) -> ``postgresql+asyncpg://...``."""
        for prefix in ("postgresql://", "postgres://"):
            if value.startswith(prefix):
                return "postgresql+asyncpg://" + value[len(prefix) :]
        return value

    def path(self, value: str) -> Path:
        """A configured path; relative ones are read from the repository root."""
        path = Path(value)
        root = _repo_root()
        return path if path.is_absolute() or root is None else root / path

    @property
    def cors_origins(self) -> list[str]:
        return [o.strip() for o in self.api_cors_origins.split(",") if o.strip()]


@lru_cache
def get_settings() -> Settings:
    return Settings()
