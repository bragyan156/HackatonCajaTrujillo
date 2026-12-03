from collections.abc import Mapping
from typing import Any
from uuid import UUID

from core.modules.auth.domain.entities import Principal
from core.modules.model_registry.application.ports import (
    ModelArtifactStoragePort,
    ModelRegistryPort,
)
from core.modules.model_registry.domain.entities import (
    Model,
    ModelDetail,
    ModelStage,
    ModelVersion,
)
from core.modules.model_registry.domain.errors import (
    ModelNotFoundError,
    ModelVersionNotFoundError,
    NoProductionVersionError,
)
from core.modules.user.domain.value_objects import WRITER_ROLES
from core.shared.application.ports import ClockPort, IdGeneratorPort


class ModelRegistryService:
    def __init__(
        self,
        registry: ModelRegistryPort,
        artifacts: ModelArtifactStoragePort,
        clock: ClockPort,
        ids: IdGeneratorPort,
    ) -> None:
        self._registry = registry
        self._artifacts = artifacts
        self._clock = clock
        self._ids = ids

    async def register_version(
        self,
        *,
        model_name: str,
        algorithm: str,
        artifact: bytes,
        metrics: Mapping[str, Any],
        training_job_id: UUID | None = None,
        dataset_version_id: UUID | None = None,
        created_by: UUID | None = None,
    ) -> ModelVersion:
        """Store a trained artifact as the next ``staging`` version (creating the model once)."""
        now = self._clock.now()
        model = await self._registry.get_model_by_name(model_name)
        if model is None:
            model = await self._registry.add_model(
                Model(self._ids.new_id(), model_name, None, created_by, now, now)
            )
        number = await self._registry.next_version_number(model.id)
        path = await self._artifacts.save(model.id, number, artifact)
        return await self._registry.add_version(
            ModelVersion(
                id=self._ids.new_id(),
                model_id=model.id,
                version=number,
                stage=ModelStage.STAGING,
                algorithm=algorithm,
                training_job_id=training_job_id,
                dataset_version_id=dataset_version_id,
                metrics=dict(metrics),
                artifact_path=path,
                created_at=now,
                updated_at=now,
            )
        )

    async def list_models(self) -> list[ModelDetail]:
        details = []
        for model in await self._registry.list_models():
            versions = await self._registry.list_versions(model.id)
            details.append(ModelDetail(model, tuple(versions)))
        return details

    async def get_model(self, model_id: UUID) -> ModelDetail:
        model = await self._registry.get_model(model_id)
        if model is None:
            raise ModelNotFoundError(model_id)
        return ModelDetail(model, tuple(await self._registry.list_versions(model_id)))

    async def get_version(self, model_id: UUID, version: int) -> ModelVersion:
        found = await self._registry.get_version(model_id, version)
        if found is None:
            raise ModelVersionNotFoundError(model_id, version)
        return found

    async def get_version_by_id(self, version_id: UUID) -> ModelVersion:
        found = await self._registry.get_version_by_id(version_id)
        if found is None:
            raise ModelNotFoundError(version_id)
        return found

    async def get_production_version(self, model_id: UUID) -> ModelVersion:
        await self.get_model(model_id)
        for version in await self._registry.list_versions(model_id):
            if version.stage is ModelStage.PRODUCTION:
                return version
        raise NoProductionVersionError(model_id)

    async def promote(self, actor: Principal, model_id: UUID, version: int) -> ModelVersion:
        """Make a version the production one; the previous production version is archived."""
        actor.require_role(*WRITER_ROLES)
        target = await self.get_version(model_id, version)
        now = self._clock.now()
        changes = [
            v.with_stage(ModelStage.ARCHIVED, now)
            for v in await self._registry.list_versions(model_id)
            if v.stage is ModelStage.PRODUCTION and v.id != target.id
        ]
        promoted = target.with_stage(ModelStage.PRODUCTION, now)
        await self._registry.update_versions([*changes, promoted])
        return promoted

    async def archive(self, actor: Principal, model_id: UUID, version: int) -> ModelVersion:
        actor.require_role(*WRITER_ROLES)
        archived = (await self.get_version(model_id, version)).with_stage(
            ModelStage.ARCHIVED, self._clock.now()
        )
        await self._registry.update_versions([archived])
        return archived

    async def load_artifact(self, version: ModelVersion) -> bytes:
        return await self._artifacts.load(version.artifact_path)
