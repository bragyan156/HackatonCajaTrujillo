import pytest
from pydantic import SecretStr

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


@pytest.mark.parametrize(
    ("source", "forecast", "portfolio"),
    [
        ("database", "SqlForecastReader", "SqlPortfolioReader"),
        ("files", "ParquetForecastReader", "ParquetPortfolioReader"),
    ],
)
async def test_data_source_selects_where_the_portfolio_and_forecast_are_read(
    source: str, forecast: str, portfolio: str
) -> None:
    container = build_container(Settings(job_queue_backend="inline", data_source=source))
    assert type(container.forecast_reader).__name__ == forecast
    assert type(container.portfolio_reader).__name__ == portfolio
    await container.aclose()


@pytest.mark.parametrize(("source", "warmed"), [("database", True), ("files", False)])
def test_warm_up_preloads_only_the_database_readers(source: str, warmed: bool) -> None:
    from core.container import warm_data_readers

    calls: list[str] = []

    class Reader:
        def latest(self) -> None:
            calls.append("forecast")

        def load(self) -> None:
            calls.append("portfolio")

    container = build_test_container(
        settings=Settings(job_queue_backend="inline", data_source=source),
        forecast_reader=Reader(),
        portfolio_reader=Reader(),
    )
    warm_data_readers(container, spawn=lambda f: f())
    assert calls == (["forecast", "portfolio"] if warmed else [])


def test_a_failed_warm_up_does_not_raise() -> None:
    from core.container import warm_data_readers

    class Down:
        def latest(self) -> None:
            raise ConnectionError("db down")

    container = build_test_container(
        settings=Settings(job_queue_backend="inline", data_source="database"),
        forecast_reader=Down(),
    )
    warm_data_readers(container, spawn=lambda f: f())


def test_data_source_defaults_to_the_database() -> None:
    assert Settings.model_fields["data_source"].default == "database"


async def test_container_services_can_be_replaced_with_plain_attributes() -> None:
    container = build_test_container()
    sentinel = object()
    container.evidence_service = sentinel  # type: ignore[assignment]
    assert container.evidence_service is sentinel


def test_risk_model_is_simulated_without_a_url_and_http_with_one() -> None:
    from core.container import build_risk_model
    from core.modules.risk import HttpRiskModel, SimulatedRiskModel

    assert isinstance(build_risk_model(Settings(_env_file=None)), SimulatedRiskModel)
    blank_url = Settings(_env_file=None, risk_model_api_url="  ")
    assert isinstance(build_risk_model(blank_url), SimulatedRiskModel)
    http_model = build_risk_model(
        Settings(
            _env_file=None,
            risk_model_api_url="https://model.test",
            risk_model_api_key=SecretStr("k"),
        )
    )
    assert isinstance(http_model, HttpRiskModel)


def test_risk_settings_defaults_and_empty_env_values(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("RISK_MODEL_API_URL", "")
    monkeypatch.setenv("RISK_MODEL_API_KEY", "")
    settings = Settings(_env_file=None)
    assert settings.risk_model_api_url == ""
    assert settings.risk_model_api_key is None
    assert settings.risk_model_timeout_seconds == 20
    assert settings.risk_forecast_cache_seconds == 300


async def test_container_exposes_the_risk_service_on_the_selected_model() -> None:
    from core.modules.risk import Hazard

    container = build_test_container()
    batch = await container.risk_service.forecast(["130101"], Hazard.RAINFALL, 30)
    assert batch.source == "simulated"
