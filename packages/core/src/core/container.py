"""Composition root: every repository, adapter and service is built here, by hand.

No DI framework. ``Container.__init__`` wires services from ports (tests pass fakes);
``build_container`` builds the real adapters from ``Settings``.
"""

import logging
from collections.abc import Mapping

from pydantic import SecretStr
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
from core.modules.evidence import (
    ClaudeImageDataExtractor,
    EvidenceRepositoryPort,
    EvidenceService,
    ImageDataExtractorPort,
    OpenAICompatibleImageDataExtractor,
    SqlAlchemyEvidenceRepository,
    UnconfiguredImageDataExtractor,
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
from core.modules.risk import (
    HttpRiskModel,
    RiskModelPort,
    RiskService,
    SimulatedRiskModel,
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
        evidence_repository: EvidenceRepositoryPort,
        image_extractor: ImageDataExtractorPort,
        risk_model: RiskModelPort,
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
        self.evidence_repository = evidence_repository
        self.image_extractor = image_extractor
        self.risk_model = risk_model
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
        self.evidence_service = EvidenceService(
            evidence_repository, storage, image_extractor, self.job_service, clock, ids
        )
        self.risk_service = RiskService(
            risk_model, clock, cache_seconds=settings.risk_forecast_cache_seconds
        )
        # Set by ``build_container`` so ``aclose`` can release what the real wiring opened.
        self.engine: AsyncEngine | None = None

    async def aclose(self) -> None:
        close = getattr(self.storage, "aclose", None)
        if close is not None:
            await close()
        if self.engine is not None:
            await self.engine.dispose()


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
        evidence_repository=SqlAlchemyEvidenceRepository(session_factory),
        image_extractor=build_image_extractor(settings),
        risk_model=build_risk_model(settings),
    )
    container.engine = engine
    return container
