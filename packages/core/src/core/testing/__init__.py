"""In-memory fakes and a ready-made test container. Test support only."""

from core.testing.container import build_test_container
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
    "SAMPLE_EXTRACTION",
    "FakeImageDataExtractor",
    "FakeTokenVerifier",
    "FixedClock",
    "InMemoryEvidenceRepository",
    "InMemoryJobRepository",
    "InMemoryObjectStorage",
    "InMemoryUserRoleRepository",
    "SequentialIds",
    "build_test_container",
]
