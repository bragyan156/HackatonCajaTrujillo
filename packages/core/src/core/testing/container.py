from typing import Any

from core.config import Settings
from core.container import Container
from core.modules.auth.domain.entities import TokenClaims
from core.modules.risk import SimulatedRiskModel
from core.shared.infrastructure.queue import InlineJobQueue
from core.testing.credit_risk import InMemoryForecastReader, InMemoryModelReports
from core.testing.evidence import FakeImageDataExtractor, InMemoryEvidenceRepository
from core.testing.memory import (
    FakeTokenVerifier,
    FixedClock,
    InMemoryJobRepository,
    InMemoryObjectStorage,
    InMemoryUserRoleRepository,
    SequentialIds,
)
from core.testing.portfolio import InMemoryPortfolioReader


def build_test_container(
    tokens: dict[str, TokenClaims] | None = None,
    settings: Settings | None = None,
    **overrides: Any,
) -> Container:
    """A container wired entirely with in-memory fakes. No database, storage or network.

    Keyword ``overrides`` replace any ``Container`` constructor argument, for example
    ``image_extractor=...`` to exercise a different extractor.
    """
    parts: dict[str, Any] = dict(
        settings=settings or Settings(job_queue_backend="inline"),
        clock=FixedClock(),
        ids=SequentialIds(),
        storage=InMemoryObjectStorage(),
        job_queue=InlineJobQueue(),
        token_verifier=FakeTokenVerifier(tokens),
        user_role_repository=InMemoryUserRoleRepository(),
        job_repository=InMemoryJobRepository(),
        evidence_repository=InMemoryEvidenceRepository(),
        image_extractor=FakeImageDataExtractor(),
        risk_model=SimulatedRiskModel(),
        forecast_reader=InMemoryForecastReader(),
        model_reports=InMemoryModelReports(),
        portfolio_reader=InMemoryPortfolioReader(),
    )
    parts.update(overrides)
    return Container(**parts)
