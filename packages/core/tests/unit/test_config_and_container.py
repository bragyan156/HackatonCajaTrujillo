import pytest

from core.config import Settings
from core.container import build_container
from core.shared.infrastructure.queue import InlineJobQueue, build_job_queue
from core.testing import build_test_container


def test_settings_parse_cors_origins_and_ignore_unrelated_vars(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv("API_CORS_ORIGINS", "http://a.test, http://b.test")
    monkeypatch.setenv("VITE_API_URL", "http://ignored")
    monkeypatch.setenv("SUPABASE_JWT_SECRET", "")
    settings = Settings()
    assert settings.cors_origins == ["http://a.test", "http://b.test"]
    assert settings.supabase_jwt_secret is None


def test_job_queue_selector_inline() -> None:
    assert isinstance(build_job_queue(Settings(job_queue_backend="inline")), InlineJobQueue)


async def test_build_container_does_not_connect_and_closes_cleanly() -> None:
    container = build_container(Settings(job_queue_backend="inline"))
    assert container.evidence_service is not None
    await container.aclose()


async def test_container_services_can_be_replaced_with_plain_attributes() -> None:
    container = build_test_container()
    sentinel = object()
    container.evidence_service = sentinel  # type: ignore[assignment]
    assert container.evidence_service is sentinel
