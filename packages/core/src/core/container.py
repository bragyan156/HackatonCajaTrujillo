"""Composition root: every repository, adapter and service is built here, by hand.

No DI framework. ``Container.__init__`` wires services from ports (tests pass fakes);
``build_container`` builds the real adapters from ``Settings``.
"""

import logging

from pydantic import SecretStr
from sqlalchemy.ext.asyncio import AsyncEngine

from core.config import Settings
from core.modules.auth import AuthService, SupabaseJwtVerifier, TokenVerifierPort
from core.modules.evidence import (
    ClaudeImageDataExtractor,
    EvidenceRepositoryPort,
    EvidenceService,
    ImageDataExtractorPort,
    OpenAICompatibleImageDataExtractor,
    SqlAlchemyEvidenceRepository,
    UnconfiguredImageDataExtractor,
)
from core.modules.job import JobRepositoryPort, JobService, SqlAlchemyJobRepository
from core.modules.risk import (
    HttpRiskModel,
    RiskModelPort,
    RiskService,
    SimulatedRiskModel,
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
        user_role_repository: UserRoleRepositoryPort,
        job_repository: JobRepositoryPort,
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
        self.user_role_repository = user_role_repository
        self.job_repository = job_repository
        self.evidence_repository = evidence_repository
        self.image_extractor = image_extractor
        self.risk_model = risk_model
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
        user_role_repository=SqlAlchemyUserRoleRepository(session_factory),
        job_repository=SqlAlchemyJobRepository(session_factory),
        evidence_repository=SqlAlchemyEvidenceRepository(session_factory),
        image_extractor=build_image_extractor(settings),
        risk_model=build_risk_model(settings),
    )
    container.engine = engine
    return container
