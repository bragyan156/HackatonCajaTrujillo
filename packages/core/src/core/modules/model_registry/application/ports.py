from collections.abc import Sequence
from typing import Protocol
from uuid import UUID

from core.modules.model_registry.domain.entities import Model, ModelVersion


class ModelRegistryPort(Protocol):
    """Metadata store for models and versions. A different backend (for example MLflow)
    can implement this port without touching the services."""

    async def add_model(self, model: Model) -> Model: ...

    async def get_model(self, model_id: UUID) -> Model | None: ...

    async def get_model_by_name(self, name: str) -> Model | None: ...

    async def list_models(self) -> list[Model]: ...

    async def add_version(self, version: ModelVersion) -> ModelVersion: ...

    async def get_version(self, model_id: UUID, version: int) -> ModelVersion | None: ...

    async def get_version_by_id(self, version_id: UUID) -> ModelVersion | None: ...

    async def list_versions(self, model_id: UUID) -> list[ModelVersion]:
        """Versions of one model, newest first."""
        ...

    async def next_version_number(self, model_id: UUID) -> int: ...

    async def update_versions(self, versions: Sequence[ModelVersion]) -> None:
        """Persist several version changes atomically (for example archive + promote)."""
        ...


class ModelArtifactStoragePort(Protocol):
    async def save(self, model_id: UUID, version: int, artifact: bytes) -> str:
        """Store the artifact and return its path (``models/{model_id}/{version}/model.joblib``)."""
        ...

    async def load(self, path: str) -> bytes: ...
