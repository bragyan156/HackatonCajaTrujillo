from core.config import Settings
from core.container import Container
from core.modules.auth.domain.entities import TokenClaims
from core.shared.infrastructure.queue import InlineJobQueue
from core.testing.memory import (
    FakeTabularFile,
    FakeTokenVerifier,
    FixedClock,
    InMemoryDatasetRepository,
    InMemoryDatasetVersionRepository,
    InMemoryJobRepository,
    InMemoryObjectStorage,
    InMemoryUserRoleRepository,
    SequentialIds,
)


def build_test_container(
    tokens: dict[str, TokenClaims] | None = None, settings: Settings | None = None
) -> Container:
    """A container wired entirely with in-memory fakes. No database, storage or network."""
    versions = InMemoryDatasetVersionRepository()
    return Container(
        settings=settings or Settings(job_queue_backend="inline"),
        clock=FixedClock(),
        ids=SequentialIds(),
        storage=InMemoryObjectStorage(),
        job_queue=InlineJobQueue(),
        token_verifier=FakeTokenVerifier(tokens),
        tabular_file=FakeTabularFile(),
        user_role_repository=InMemoryUserRoleRepository(),
        dataset_repository=InMemoryDatasetRepository(versions),
        dataset_version_repository=versions,
        job_repository=InMemoryJobRepository(),
    )
