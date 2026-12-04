"""In-memory fakes and a ready-made test container. Test support only."""

from core.testing.container import build_test_container
from core.testing.credit_risk import (
    SAMPLE_DATA_UNTIL,
    InMemoryForecastReader,
    InMemoryModelReports,
    sample_forecast_run,
)
from core.testing.evidence import (
    SAMPLE_EXTRACTION,
    FakeImageDataExtractor,
    InMemoryEvidenceRepository,
)
from core.testing.memory import (
    FakeTokenVerifier,
    FixedClock,
    InMemoryJobRepository,
    InMemoryObjectStorage,
    InMemoryUserRoleRepository,
    SequentialIds,
)
from core.testing.portfolio import (
    SAMPLE_CONFIG,
    InMemoryPortfolioReader,
    sample_client,
    sample_portfolio_data,
)

__all__ = [
    "SAMPLE_CONFIG",
    "SAMPLE_DATA_UNTIL",
    "SAMPLE_EXTRACTION",
    "FakeImageDataExtractor",
    "FakeTokenVerifier",
    "FixedClock",
    "InMemoryEvidenceRepository",
    "InMemoryForecastReader",
    "InMemoryJobRepository",
    "InMemoryModelReports",
    "InMemoryObjectStorage",
    "InMemoryPortfolioReader",
    "InMemoryUserRoleRepository",
    "SequentialIds",
    "build_test_container",
    "sample_client",
    "sample_forecast_run",
    "sample_portfolio_data",
]
