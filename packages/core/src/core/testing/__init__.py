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

__all__ = [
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
    "InMemoryUserRoleRepository",
    "SequentialIds",
    "build_test_container",
    "sample_forecast_run",
]
