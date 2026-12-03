"""Composition root: every repository, adapter and service is built here, by hand.

No DI framework. ``Container.__init__`` wires services from ports (tests pass fakes);
``build_container`` builds the real adapters from ``Settings``.
"""

from sqlalchemy.ext.asyncio import AsyncEngine

from core.config import Settings
from core.modules.auth import AuthService, SupabaseJwtVerifier, TokenVerifierPort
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
from core.modules.job import JobRepositoryPort, JobService, SqlAlchemyJobRepository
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
    )
    container.engine = engine
    return container
