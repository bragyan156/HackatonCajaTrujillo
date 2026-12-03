from collections.abc import Mapping, Sequence
from typing import Any
from uuid import UUID

from core.modules.auth.domain.entities import Principal
from core.modules.dataset.application.services.dataset_version_service import (
    DatasetVersionService,
)
from core.modules.inference.application.cache import LoadedModelCache
from core.modules.inference.application.ports import (
    PredictionBatchRepositoryPort,
    PredictorPort,
)
from core.modules.inference.domain.entities import PredictionBatch
from core.modules.inference.domain.errors import PredictionBatchNotFoundError
from core.modules.job.application.services.job_service import JobService
from core.modules.job.domain.entities import JobType
from core.modules.model_registry.application.services.model_registry_service import (
    ModelRegistryService,
)
from core.modules.model_registry.domain.entities import ModelVersion
from core.modules.user.domain.value_objects import WRITER_ROLES
from core.shared.application.ports import ClockPort, IdGeneratorPort, ObjectStoragePort
from core.shared.domain.errors import ValidationError
from core.shared.domain.run_status import RunStatus

PARQUET_CONTENT_TYPE = "application/vnd.apache.parquet"


class InferenceService:
    """Online predictions with the production model; batch predictions as a tracked job.

    Batch output goes to ``reports/{dataset_id}/predictions/{batch_id}.parquet``.
    """

    def __init__(
        self,
        batches: PredictionBatchRepositoryPort,
        registry: ModelRegistryService,
        versions: DatasetVersionService,
        predictor: PredictorPort,
        cache: LoadedModelCache,
        storage: ObjectStoragePort,
        jobs: JobService,
        clock: ClockPort,
        ids: IdGeneratorPort,
    ) -> None:
        self._batches = batches
        self._registry = registry
        self._versions = versions
        self._predictor = predictor
        self._cache = cache
        self._storage = storage
        self._jobs = jobs
        self._clock = clock
        self._ids = ids

    async def predict(
        self, model_id: UUID, rows: Sequence[Mapping[str, Any]]
    ) -> tuple[list[Any], int]:
        if not rows:
            raise ValidationError("rows must not be empty")
        version = await self._registry.get_production_version(model_id)
        model = await self._load(version)
        return self._predictor.predict(model, rows), version.version

    async def start_batch(
        self, actor: Principal, model_id: UUID, dataset_version_id: UUID
    ) -> PredictionBatch:
        actor.require_role(*WRITER_ROLES)
        model_version = await self._registry.get_production_version(model_id)
        await self._versions.get_version(dataset_version_id)
        batch_id = self._ids.new_id()
        job = await self._jobs.create(
            JobType.BATCH_INFERENCE,
            {
                "batch_id": str(batch_id),
                "model_id": str(model_id),
                "dataset_version_id": str(dataset_version_id),
            },
            actor.user_id,
        )
        now = self._clock.now()
        batch = await self._batches.add(
            PredictionBatch(
                id=batch_id,
                model_version_id=model_version.id,
                dataset_version_id=dataset_version_id,
                job_id=job.id,
                status=RunStatus.QUEUED,
                output_path=None,
                row_count=None,
                error=None,
                created_by=actor.user_id,
                created_at=now,
                updated_at=now,
            )
        )
        try:
            await self._jobs.enqueue(job)
        except Exception as exc:
            await self._batches.update(batch.fail(f"enqueue failed: {exc}", self._clock.now()))
            raise
        return batch

    async def execute_batch(self, job_id: UUID) -> None:
        """Called by the worker processor."""
        batch = await self._batches.get_by_job_id(job_id)
        if batch is None:
            raise PredictionBatchNotFoundError(job_id)
        await self._jobs.mark_running(job_id)
        batch = await self._batches.update(batch.start(self._clock.now()))
        try:
            model_version = await self._registry.get_version_by_id(batch.model_version_id)
            model = await self._load(model_version)
            data_version = await self._versions.get_version(batch.dataset_version_id)
            table = self._predictor.predict_parquet(
                model, await self._versions.read_data(data_version)
            )
            path = f"reports/{data_version.dataset_id}/predictions/{batch.id}.parquet"
            await self._storage.upload(
                path, table.parquet, content_type=PARQUET_CONTENT_TYPE, upsert=True
            )
        except Exception as exc:
            await self._batches.update(batch.fail(str(exc), self._clock.now()))
            await self._jobs.mark_failed(job_id, str(exc))
            return
        await self._batches.update(batch.succeed(path, table.row_count, self._clock.now()))
        await self._jobs.mark_succeeded(
            job_id, {"batch_id": str(batch.id), "output_path": path, "row_count": table.row_count}
        )

    async def list_batches(self) -> list[PredictionBatch]:
        return await self._batches.list()

    async def _load(self, version: ModelVersion) -> Any:
        async def loader() -> Any:
            return self._predictor.load(await self._registry.load_artifact(version))

        return await self._cache.get_or_load(version.model_id, version.version, loader)
