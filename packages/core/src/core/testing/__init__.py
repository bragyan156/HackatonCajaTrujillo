"""In-memory fakes and a ready-made test container. Test support only."""

from core.testing.container import build_test_container
from core.testing.credit_risk import (
    SAMPLE_DATA_UNTIL,
    InMemoryForecastReader,
    InMemoryModelReports,
    sample_forecast_run,
)
from core.testing.flow import (
    SAMPLE_CSV,
    FakeCipher,
    FakeCleaningEngine,
    FakeConnector,
    FakeModelTrainer,
    FakePredictor,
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

__all__ = [
    "SAMPLE_CSV",
    "SAMPLE_DATA_UNTIL",
    "FakeCipher",
    "FakeCleaningEngine",
    "FakeConnector",
    "FakeModelTrainer",
    "FakePredictor",
    "FakeTabularFile",
    "FakeTokenVerifier",
    "FixedClock",
    "InMemoryDatasetRepository",
    "InMemoryDatasetVersionRepository",
    "InMemoryForecastReader",
    "InMemoryJobRepository",
    "InMemoryModelReports",
    "InMemoryObjectStorage",
    "InMemoryUserRoleRepository",
    "SequentialIds",
    "build_test_container",
    "sample_forecast_run",
]
