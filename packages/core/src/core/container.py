"""Composition root: every repository, adapter and service is built here, by hand.

No DI framework. ``Container.__init__`` wires services from ports (tests pass fakes);
``build_container`` builds the real adapters from ``Settings``.
"""

from collections.abc import Mapping, Sequence
from pathlib import Path

from sqlalchemy.ext.asyncio import AsyncEngine

from core.config import Settings
from core.modules.auth import AuthService, SupabaseJwtVerifier, TokenVerifierPort
from core.modules.cleaning import (
    CleaningEnginePort,
    CleaningRunRepositoryPort,
    CleaningService,
    PipelineRepositoryPort,
    PolarsCleaningEngine,
    SqlAlchemyCleaningRunRepository,
    SqlAlchemyPipelineRepository,
    default_steps,
)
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
    SyntheticPortfolioGenerator,
    arrears_candidates,
)
from core.modules.dataset import (
    DatasetRepositoryPort,
    DatasetService,
    DatasetVersionRepositoryPort,
    DatasetVersionService,
    PolarsTabularFile,
    SqlAlchemyDatasetRepository,
    SqlAlchemyDatasetVersionRepository,
    TabularFilePort,
)
from core.modules.extraction import (
    ExtractionRunRepositoryPort,
    ExtractionService,
    SqlAlchemyExtractionRunRepository,
)
from core.modules.inference import (
    InferenceService,
    JoblibModelPredictor,
    LoadedModelCache,
    PredictionBatchRepositoryPort,
    PredictorPort,
    SqlAlchemyPredictionBatchRepository,
)
from core.modules.job import JobRepositoryPort, JobService, SqlAlchemyJobRepository
from core.modules.model_registry import (
    BucketModelArtifactStorage,
    ModelArtifactStoragePort,
    ModelRegistryPort,
    ModelRegistryService,
    SqlAlchemyModelRegistry,
)
from core.modules.raw_ingestion import (
    DEFAULT_CATALOG,
    CsvManifest,
    HttpxRawFetcher,
    LocalInbox,
    LocalRawStore,
    RawIngestionService,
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
from core.modules.source import (
    FernetSecretCipher,
    FileCsvConnector,
    SampleDataConnector,
    SecretCipherPort,
    SourceConnectorPort,
    SourceRepositoryPort,
    SourceService,
    SourceType,
    SqlAlchemySourceRepository,
)
from core.modules.training import (
    ModelTrainerPort,
    SklearnModelTrainer,
    SqlAlchemyTrainingJobRepository,
    TrainingJobRepositoryPort,
    TrainingService,
)
from core.modules.user import SqlAlchemyUserRoleRepository, UserRoleRepositoryPort, UserService
from core.shared.application.ports import (
    ClockPort,
    IdGeneratorPort,
    JobQueuePort,
    ObjectStoragePort,
)
from core.shared.infrastructure.clock import SystemClock, UuidGenerator
from core.shared.infrastructure.db import create_engine, create_session_factory
from core.shared.infrastructure.queue import build_job_queue
from core.shared.infrastructure.storage import SupabaseObjectStorage
from core.shared.infrastructure.supabase import SupabaseApiConfig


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
        tabular_file: TabularFilePort,
        user_role_repository: UserRoleRepositoryPort,
        dataset_repository: DatasetRepositoryPort,
        dataset_version_repository: DatasetVersionRepositoryPort,
        job_repository: JobRepositoryPort,
        source_repository: SourceRepositoryPort,
        secret_cipher: SecretCipherPort,
        source_connectors: Mapping[SourceType, SourceConnectorPort],
        extraction_run_repository: ExtractionRunRepositoryPort,
        pipeline_repository: PipelineRepositoryPort,
        cleaning_run_repository: CleaningRunRepositoryPort,
        cleaning_engine: CleaningEnginePort,
        training_job_repository: TrainingJobRepositoryPort,
        model_trainer: ModelTrainerPort,
        model_registry: ModelRegistryPort,
        model_artifacts: ModelArtifactStoragePort,
        prediction_batch_repository: PredictionBatchRepositoryPort,
        predictor: PredictorPort,
        forecast_reader: ForecastReaderPort,
        model_reports: ModelReportPort,
    ) -> None:
        self.settings = settings
        # ports / adapters
        self.clock = clock
        self.ids = ids
        self.storage = storage
        self.job_queue = job_queue
        self.token_verifier = token_verifier
        self.tabular_file = tabular_file
        self.user_role_repository = user_role_repository
        self.dataset_repository = dataset_repository
        self.dataset_version_repository = dataset_version_repository
        self.job_repository = job_repository
        self.source_repository = source_repository
        self.secret_cipher = secret_cipher
        self.source_connectors = source_connectors
        self.extraction_run_repository = extraction_run_repository
        self.pipeline_repository = pipeline_repository
        self.cleaning_run_repository = cleaning_run_repository
        self.cleaning_engine = cleaning_engine
        self.training_job_repository = training_job_repository
        self.model_trainer = model_trainer
        self.model_registry = model_registry
        self.model_artifacts = model_artifacts
        self.prediction_batch_repository = prediction_batch_repository
        self.predictor = predictor
        self.forecast_reader = forecast_reader
        self.model_reports = model_reports
        self.model_cache = LoadedModelCache()
        # services
        self.user_service = UserService(user_role_repository)
        self.auth_service = AuthService(token_verifier, self.user_service)
        self.dataset_service = DatasetService(
            dataset_repository, dataset_version_repository, clock, ids
        )
        self.dataset_version_service = DatasetVersionService(
            dataset_repository, dataset_version_repository, storage, tabular_file, clock, ids
        )
        self.job_service = JobService(job_repository, job_queue, clock, ids)
        self.source_service = SourceService(
            source_repository, secret_cipher, source_connectors, clock, ids
        )
        self.extraction_service = ExtractionService(
            extraction_run_repository,
            self.source_service,
            self.dataset_service,
            self.dataset_version_service,
            self.job_service,
            clock,
            ids,
        )
        self.cleaning_service = CleaningService(
            pipeline_repository,
            cleaning_run_repository,
            self.dataset_service,
            self.dataset_version_service,
            cleaning_engine,
            storage,
            self.job_service,
            clock,
            ids,
        )
        self.model_registry_service = ModelRegistryService(
            model_registry, model_artifacts, clock, ids
        )
        self.training_service = TrainingService(
            training_job_repository,
            self.dataset_service,
            self.dataset_version_service,
            model_trainer,
            self.model_registry_service,
            self.job_service,
            clock,
            ids,
        )
        self.inference_service = InferenceService(
            prediction_batch_repository,
            self.model_registry_service,
            self.dataset_version_service,
            predictor,
            self.model_cache,
            storage,
            self.job_service,
            clock,
            ids,
        )
        self.credit_risk_service = ProvisionForecastQueryService(forecast_reader, model_reports)
        # Set by ``build_container`` so ``aclose`` can release what the real wiring opened.
        self.engine: AsyncEngine | None = None

    async def aclose(self) -> None:
        close = getattr(self.storage, "aclose", None)
        if close is not None:
            await close()
        if self.engine is not None:
            await self.engine.dispose()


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
        tabular_file=PolarsTabularFile(),
        user_role_repository=SqlAlchemyUserRoleRepository(session_factory),
        dataset_repository=SqlAlchemyDatasetRepository(session_factory),
        dataset_version_repository=SqlAlchemyDatasetVersionRepository(session_factory),
        job_repository=SqlAlchemyJobRepository(session_factory),
        source_repository=SqlAlchemySourceRepository(session_factory),
        secret_cipher=FernetSecretCipher(
            settings.credentials_encryption_key.get_secret_value()
            if settings.credentials_encryption_key
            else None
        ),
        source_connectors={
            SourceType.FILE: FileCsvConnector(storage),
            SourceType.API: SampleDataConnector(SourceType.API),
            SourceType.DATABASE: SampleDataConnector(SourceType.DATABASE),
            SourceType.SCRAPING: SampleDataConnector(SourceType.SCRAPING),
        },
        extraction_run_repository=SqlAlchemyExtractionRunRepository(session_factory),
        pipeline_repository=SqlAlchemyPipelineRepository(session_factory),
        cleaning_run_repository=SqlAlchemyCleaningRunRepository(session_factory),
        cleaning_engine=PolarsCleaningEngine(default_steps()),
        training_job_repository=SqlAlchemyTrainingJobRepository(session_factory),
        model_trainer=SklearnModelTrainer(),
        model_registry=SqlAlchemyModelRegistry(session_factory),
        model_artifacts=BucketModelArtifactStorage(storage),
        prediction_batch_repository=SqlAlchemyPredictionBatchRepository(session_factory),
        predictor=JoblibModelPredictor(),
        forecast_reader=ParquetForecastReader(settings.path(settings.credit_risk_predictions_dir)),
        model_reports=JsonModelReports(
            settings.path(settings.credit_risk_models_dir),
            settings.path(settings.risk_forecast_models_dir),
        ),
    )
    container.engine = engine
    return container


def build_raw_ingestion_service(root: Path) -> RawIngestionService:
    """Raw files on local disk under ``root`` (no database or bucket needed)."""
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
    """Reads the raw files listed in ``raw_root/manifest.csv``; writes under ``output_root``."""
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
    """Compares the candidate models on ``dataset_path``; writes under ``output_root/<date>``."""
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
    """Forecast experiments under ``experiments_root/h<N>``; models saved in ``models_root``.

    ``only`` limits the ML families compared (the baselines always run)."""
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
    """District + future month -> probability, using the models saved in ``models_root``."""
    return RiskForecastService(
        features=ParquetForecastFeatures(dataset_path),
        store=JoblibForecastModelStore(models_root),
    )


def build_portfolio_service(climate_dataset: Path, output_root: Path) -> PortfolioService:
    """Synthetic portfolio driven by the climate history of ``climate_dataset``; written to
    ``output_root/<YYYY-MM-DD>/``."""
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
    """Arrears model trained on a portfolio plus the climate forecast of ``forecast_models``.

    Compares every model family (or the ones in ``only``) and keeps the best one."""
    return ArrearsTrainingService(
        data=PolarsArrearsData(ClimateOutlook(climate_dataset, forecast_models)),
        trainers=arrears_candidates(only),
        store=JoblibArrearsModelStore(arrears_models),
        clock=SystemClock(),
    )


def build_provision_forecast_service(
    climate_dataset: Path, forecast_models: Path, arrears_models: Path, output_root: Path
) -> ProvisionForecastService:
    """Districts, affected clients and provision expense for the next 1..6 months; written to
    ``output_root/<last data month>/``."""
    return ProvisionForecastService(
        data=PolarsArrearsData(ClimateOutlook(climate_dataset, forecast_models)),
        store=JoblibArrearsModelStore(arrears_models),
        writer=ParquetForecastWriter(),
        clock=SystemClock(),
        output_root=output_root,
    )
