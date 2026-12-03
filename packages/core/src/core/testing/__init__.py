"""In-memory fakes and a ready-made test container. Test support only."""

from core.testing.container import build_test_container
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
    "FakeTabularFile",
    "FakeTokenVerifier",
    "FixedClock",
    "InMemoryDatasetRepository",
    "InMemoryDatasetVersionRepository",
    "InMemoryJobRepository",
    "InMemoryObjectStorage",
    "InMemoryUserRoleRepository",
    "SequentialIds",
    "build_test_container",
]
