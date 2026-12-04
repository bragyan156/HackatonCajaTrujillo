from typing import Any

from core.config import Settings
from core.container import Container
from core.modules.auth.domain.entities import TokenClaims
from core.modules.source.domain.entities import SourceType
from core.shared.infrastructure.queue import InlineJobQueue
from core.testing.cauce import InMemoryCauceRepository
from core.testing.evidence import FakeImageDataExtractor, InMemoryEvidenceRepository
from core.testing.flow import (
    FakeCipher,
    FakeCleaningEngine,
    FakeConnector,
    FakeModelTrainer,
    FakePredictor,
    InMemoryCleaningRunRepository,
    InMemoryExtractionRunRepository,
    InMemoryModelArtifactStorage,
    InMemoryModelRegistry,
    InMemoryPipelineRepository,
    InMemoryPredictionBatchRepository,
    InMemorySourceRepository,
    InMemoryTrainingJobRepository,
)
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
    tokens: dict[str, TokenClaims] | None = None,
    settings: Settings | None = None,
    **overrides: Any,
) -> Container:
    """A container wired entirely with in-memory fakes. No database, storage or network.

    Keyword ``overrides`` replace any ``Container`` constructor argument, for example
    ``model_trainer=SklearnModelTrainer()`` to exercise a real adapter on in-memory storage.
    """
    versions = InMemoryDatasetVersionRepository()
    parts: dict[str, Any] = dict(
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
        source_repository=InMemorySourceRepository(),
        secret_cipher=FakeCipher(),
        source_connectors={t: FakeConnector(t) for t in SourceType},
        extraction_run_repository=InMemoryExtractionRunRepository(),
        pipeline_repository=InMemoryPipelineRepository(),
        cleaning_run_repository=InMemoryCleaningRunRepository(),
        cleaning_engine=FakeCleaningEngine(),
        training_job_repository=InMemoryTrainingJobRepository(),
        model_trainer=FakeModelTrainer(),
        model_registry=InMemoryModelRegistry(),
        model_artifacts=InMemoryModelArtifactStorage(),
        prediction_batch_repository=InMemoryPredictionBatchRepository(),
        predictor=FakePredictor(),
        evidence_repository=InMemoryEvidenceRepository(),
        image_extractor=FakeImageDataExtractor(),
        cauce_repository=InMemoryCauceRepository(),
    )
    parts.update(overrides)
    return Container(**parts)
