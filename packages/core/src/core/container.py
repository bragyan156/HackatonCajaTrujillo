"""Composition root: every repository, adapter and service is built here, by hand.

No DI framework. ``Container.__init__`` wires services from ports (tests pass fakes);
``build_container`` builds the real adapters from ``Settings``.
"""

import logging
from collections.abc import Mapping, Sequence
from pathlib import Path
from typing import Any
from uuid import UUID

from pydantic import SecretStr
from sqlalchemy.ext.asyncio import AsyncEngine

from core.config import Settings
from core.modules.auth import AuthService, SupabaseJwtVerifier, TokenVerifierPort
from core.modules.credit_risk import (
    ArrearsTrainingService,
    ClimateOutlook,
    ForecastReaderPort,
    JoblibArrearsModelStore,
    JsonModelReports,
    ModelReportPort,
    ParquetForecastReader,
    ParquetForecastWriter,
    PolarsArrearsData,
    PortfolioService,
    ProvisionForecastQueryService,
    ProvisionForecastService,
    SqlForecastReader,
    SyntheticPortfolioGenerator,
    arrears_candidates,
)
from core.modules.evidence import (
    ClaudeImageDataExtractor,
    EvidenceRepositoryPort,
    EvidenceService,
    ImageDataExtractorPort,
    OpenAICompatibleImageDataExtractor,
    SqlAlchemyEvidenceRepository,
    UnconfiguredImageDataExtractor,
)
from core.modules.job import JobRepositoryPort, JobService, JobType, SqlAlchemyJobRepository
from core.modules.portfolio import (
    CarteraLoadService,
    ParquetCarteraSource,
    ParquetPortfolioReader,
    PortfolioConfig,
    PortfolioQueryService,
    PortfolioReaderPort,
    SqlCarteraSink,
    SqlPortfolioReader,
)
from core.modules.raw_ingestion import (
    DEFAULT_CATALOG,
    CsvManifest,
    HttpxRawFetcher,
    LocalInbox,
    LocalRawStore,
    RawIngestionService,
)
from core.modules.risk import (
    HttpRiskModel,
    RiskModelPort,
    RiskService,
    SimulatedRiskModel,
)
from core.modules.risk_dataset import PolarsRiskDatasetEngine, RiskDatasetService
from core.modules.risk_model import (
    ExperimentSettings,
    FileExperimentWriter,
    JoblibForecastModelStore,
    ParquetExperimentData,
    ParquetForecastData,
    ParquetForecastFeatures,
    PlattCalibrator,
    RiskForecastService,
    RiskForecastTrainingService,
    RiskModelExperimentService,
    ShapExplainer,
    default_candidates,
    forecast_candidates,
)
from core.modules.user import SqlAlchemyUserRoleRepository, UserRoleRepositoryPort, UserService
from core.shared.application.ports import (
    ClockPort,
    IdGeneratorPort,
    JobQueuePort,
    ObjectStoragePort,
)
from core.shared.infrastructure.clock import SystemClock, UuidGenerator
from core.shared.infrastructure.db import create_engine, create_session_factory, make_fetch
from core.shared.infrastructure.queue import InlineJobQueue, build_job_queue
from core.shared.infrastructure.refreshing import Spawn, spawn_thread
from core.shared.infrastructure.storage import SupabaseObjectStorage
from core.shared.infrastructure.supabase import SupabaseApiConfig

logger = logging.getLogger(__name__)


class Container:
    """Holds the wired object graph. Every attribute is plain, so tests may replace any of them."""

    def __init__(
        self,
        *,
        settings: Settings,
        clock: ClockPort,
        ids: IdGeneratorPort,
        storage: ObjectStoragePort,
        job_queue: JobQueuePort,
        token_verifier: TokenVerifierPort,
        user_role_repository: UserRoleRepositoryPort,
        job_repository: JobRepositoryPort,
        evidence_repository: EvidenceRepositoryPort,
        image_extractor: ImageDataExtractorPort,
        risk_model: RiskModelPort,
        forecast_reader: ForecastReaderPort,
        model_reports: ModelReportPort,
        portfolio_reader: PortfolioReaderPort,
    ) -> None:
        self.settings = settings
        # ports / adapters
        self.clock = clock
        self.ids = ids
        self.storage = storage
        self.job_queue = job_queue
        self.token_verifier = token_verifier
        self.user_role_repository = user_role_repository
        self.job_repository = job_repository
        self.evidence_repository = evidence_repository
        self.image_extractor = image_extractor
        self.risk_model = risk_model
        self.forecast_reader = forecast_reader
        self.model_reports = model_reports
        self.portfolio_reader = portfolio_reader
        # services
        self.user_service = UserService(user_role_repository)
        self.auth_service = AuthService(token_verifier, self.user_service)
        self.job_service = JobService(job_repository, job_queue, clock, ids)
        self.evidence_service = EvidenceService(
            evidence_repository, storage, image_extractor, self.job_service, clock, ids
        )
        self.risk_service = RiskService(
            risk_model, clock, cache_seconds=settings.risk_forecast_cache_seconds
        )
        self.credit_risk_service = ProvisionForecastQueryService(forecast_reader, model_reports)
        self.portfolio_query_service = PortfolioQueryService(
            portfolio_reader, portfolio_config(settings)
        )
        # Set by ``build_container`` so ``aclose`` can release what the real wiring opened.
        self.engine: AsyncEngine | None = None

    async def aclose(self) -> None:
        close = getattr(self.storage, "aclose", None)
        if close is not None:
            await close()
        if self.engine is not None:
            await self.engine.dispose()


def portfolio_config(settings: Settings) -> PortfolioConfig:
    return PortfolioConfig(
        zone_name=settings.portfolio_zone_name,
        zone_departments=tuple(
            d.strip().upper() for d in settings.portfolio_zone_departments.split(",") if d.strip()
        ),
        manager_name=settings.portfolio_manager_name,
        demo_advisor_id=settings.portfolio_demo_advisor_id,
    )


def build_image_extractor(settings: Settings) -> ImageDataExtractorPort:
    """An OpenAI-compatible gateway when its URL and key are set, else Claude when
    ``ANTHROPIC_API_KEY`` is set; otherwise extraction is disabled."""

    def secret(value: SecretStr | None) -> str:
        return value.get_secret_value().strip() if value else ""

    gateway_key = secret(settings.image_extraction_api_key)
    if settings.image_extraction_base_url.strip() and gateway_key:
        return OpenAICompatibleImageDataExtractor(
            base_url=settings.image_extraction_base_url.strip(),
            api_key=gateway_key,
            model=settings.image_extraction_model,
        )
    key = secret(settings.anthropic_api_key)
    if not key:
        return UnconfiguredImageDataExtractor()
    return ClaudeImageDataExtractor(api_key=key, model=settings.image_extraction_model)


def build_risk_model(settings: Settings) -> RiskModelPort:
    """The deployed model when ``RISK_MODEL_API_URL`` is set, otherwise the simulated one."""
    url = settings.risk_model_api_url.strip()
    if not url:
        logger.info("RISK_MODEL_API_URL is not set: risk forecasts are simulated")
        return SimulatedRiskModel()
    logger.info("Risk forecasts come from the model API at %s", url)
    key = (
        settings.risk_model_api_key.get_secret_value().strip()
        if settings.risk_model_api_key
        else ""
    )
    return HttpRiskModel(
        base_url=url, api_key=key or None, timeout=settings.risk_model_timeout_seconds
    )


def build_data_readers(settings: Settings) -> tuple[ForecastReaderPort, PortfolioReaderPort]:
    """The provision forecast and the portfolio, from the database or from the files."""
    if settings.data_source == "database":
        fetch = make_fetch(settings.database_url)
        ttl = settings.data_cache_seconds
        return SqlForecastReader(fetch, ttl), SqlPortfolioReader(fetch, ttl)
    predictions = settings.path(settings.credit_risk_predictions_dir)
    return ParquetForecastReader(predictions), ParquetPortfolioReader(
        settings.path(settings.portfolio_dir), predictions
    )


def warm_data_readers(container: Container, spawn: Spawn = spawn_thread) -> None:
    """Load the portfolio and the forecast in the background, so the first request does not
    wait for the database. Only for the database source; failures are logged, not raised."""
    if container.settings.data_source != "database":
        return

    def warm() -> None:
        try:
            container.forecast_reader.latest()
            container.portfolio_reader.load()
            logger.info("Portfolio and provision forecast loaded from the database")
        except Exception:
            logger.warning("Could not preload the portfolio from the database", exc_info=True)

    spawn(warm)


def register_inline_job_handlers(container: Container) -> None:
    """With ``JOB_QUEUE_BACKEND=inline`` the api runs its jobs in-process, inside the request
    that enqueues them: no worker or Redis needed, the request waits for the job instead."""
    queue = container.job_queue
    if not isinstance(queue, InlineJobQueue):
        return

    async def image_extraction(job_id: UUID, _payload: Mapping[str, Any]) -> None:
        await container.evidence_service.execute_extraction(job_id)

    queue.register(JobType.IMAGE_EXTRACTION.value, image_extraction)


def build_container(settings: Settings) -> Container:
    """Real wiring. Creating the engine does not connect to the database."""
    engine = create_engine(settings.database_url)
    session_factory = create_session_factory(engine)
    storage = SupabaseObjectStorage(
        SupabaseApiConfig(
            url=settings.supabase_url,
            public_url=settings.supabase_public_url,
            service_role_key=settings.supabase_service_role_key.get_secret_value(),
            bucket=settings.supabase_storage_bucket,
        )
    )
    jwt_secret = (
        settings.supabase_jwt_secret.get_secret_value() if settings.supabase_jwt_secret else None
    )
    forecast_reader, portfolio_reader = build_data_readers(settings)
    container = Container(
        settings=settings,
        clock=SystemClock(),
        ids=UuidGenerator(),
        storage=storage,
        job_queue=build_job_queue(settings),
        token_verifier=SupabaseJwtVerifier(
            supabase_url=settings.supabase_url,
            audience=settings.supabase_jwt_audience,
            secret=jwt_secret,
        ),
        user_role_repository=SqlAlchemyUserRoleRepository(session_factory),
        job_repository=SqlAlchemyJobRepository(session_factory),
        evidence_repository=SqlAlchemyEvidenceRepository(session_factory),
        image_extractor=build_image_extractor(settings),
        risk_model=build_risk_model(settings),
        forecast_reader=forecast_reader,
        model_reports=JsonModelReports(
            settings.path(settings.credit_risk_models_dir),
            settings.path(settings.risk_forecast_models_dir),
        ),
        portfolio_reader=portfolio_reader,
    )
    container.engine = engine
    register_inline_job_handlers(container)
    return container


def build_raw_ingestion_service(root: Path) -> RawIngestionService:
    store = LocalRawStore(root)
    return RawIngestionService(
        catalog=DEFAULT_CATALOG,
        fetcher=HttpxRawFetcher(store.staging_dir),
        inbox=LocalInbox(root),
        store=store,
        manifest=CsvManifest(root),
        clock=SystemClock(),
    )


def build_risk_dataset_service(raw_root: Path, output_root: Path) -> RiskDatasetService:
    return RiskDatasetService(
        manifest=CsvManifest(raw_root),
        engine=PolarsRiskDatasetEngine(),
        clock=SystemClock(),
        raw_root=raw_root,
        output_root=output_root,
    )


def build_risk_model_service(
    dataset_path: Path,
    output_root: Path,
    *,
    max_trials: int = 20,
    maxent_rows: int = 50_000,
    shap_rows: int = 2000,
    only: Sequence[str] | None = None,
) -> RiskModelExperimentService:
    return RiskModelExperimentService(
        data=ParquetExperimentData(),
        candidates=default_candidates(max_trials=max_trials, maxent_rows=maxent_rows, only=only),
        explainer=ShapExplainer(),
        writer=FileExperimentWriter(),
        clock=SystemClock(),
        dataset_path=dataset_path,
        output_root=output_root,
        settings=ExperimentSettings(seed=42, shap_rows=shap_rows),
    )


def build_risk_forecast_training_service(
    dataset_path: Path,
    experiments_root: Path,
    models_root: Path,
    *,
    max_trials: int = 8,
    only: Sequence[str] | None = None,
) -> RiskForecastTrainingService:
    clock = SystemClock()

    def experiment_for(horizon: int) -> RiskModelExperimentService:
        return RiskModelExperimentService(
            data=ParquetForecastData(horizon),
            candidates=forecast_candidates(max_trials=max_trials, only=only),
            explainer=ShapExplainer(),
            writer=FileExperimentWriter(),
            clock=clock,
            dataset_path=dataset_path,
            output_root=experiments_root / f"h{horizon}",
            settings=ExperimentSettings(seed=42),
        )

    return RiskForecastTrainingService(
        experiment_for=experiment_for,
        features=ParquetForecastFeatures(dataset_path),
        calibrator=PlattCalibrator(),
        store=JoblibForecastModelStore(models_root),
        clock=clock,
    )


def build_risk_forecast_service(dataset_path: Path, models_root: Path) -> RiskForecastService:
    return RiskForecastService(
        features=ParquetForecastFeatures(dataset_path),
        store=JoblibForecastModelStore(models_root),
    )


def build_portfolio_service(climate_dataset: Path, output_root: Path) -> PortfolioService:
    return PortfolioService(
        generator=SyntheticPortfolioGenerator(climate_dataset),
        clock=SystemClock(),
        output_root=output_root,
    )


def build_arrears_training_service(
    climate_dataset: Path,
    forecast_models: Path,
    arrears_models: Path,
    *,
    only: Sequence[str] | None = None,
) -> ArrearsTrainingService:
    return ArrearsTrainingService(
        data=PolarsArrearsData(ClimateOutlook(climate_dataset, forecast_models)),
        trainers=arrears_candidates(only),
        store=JoblibArrearsModelStore(arrears_models),
        clock=SystemClock(),
    )


def build_provision_forecast_service(
    climate_dataset: Path, forecast_models: Path, arrears_models: Path, output_root: Path
) -> ProvisionForecastService:
    return ProvisionForecastService(
        data=PolarsArrearsData(ClimateOutlook(climate_dataset, forecast_models)),
        store=JoblibArrearsModelStore(arrears_models),
        writer=ParquetForecastWriter(),
        clock=SystemClock(),
        output_root=output_root,
    )


def build_cartera_load_service(
    settings: Settings, cartera_dir: Path, forecast_dir: Path, dataset: Path
) -> CarteraLoadService:
    """Loads the synthetic portfolio and its forecast into ``DATABASE_URL``."""
    return CarteraLoadService(
        source=ParquetCarteraSource(cartera_dir, forecast_dir, dataset),
        sink=SqlCarteraSink(create_engine(settings.database_url)),
    )
