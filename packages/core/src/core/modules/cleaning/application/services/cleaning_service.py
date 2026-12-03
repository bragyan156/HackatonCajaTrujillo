import json
from collections.abc import Sequence
from uuid import UUID

from core.modules.auth.domain.entities import Principal
from core.modules.cleaning.application.ports import (
    CleaningEnginePort,
    CleaningRunRepositoryPort,
    PipelineRepositoryPort,
)
from core.modules.cleaning.domain.entities import CleaningPipeline, CleaningRun, CleaningStep
from core.modules.cleaning.domain.errors import (
    CleaningRunNotFoundError,
    DuplicatePipelineError,
    PipelineNotFoundError,
)
from core.modules.dataset.application.services.dataset_service import DatasetService
from core.modules.dataset.application.services.dataset_version_service import (
    DatasetVersionService,
)
from core.modules.dataset.domain.value_objects import DatasetStage, StoragePath
from core.modules.job.application.services.job_service import JobService
from core.modules.job.domain.entities import JobType
from core.modules.user.domain.value_objects import WRITER_ROLES
from core.shared.application.ports import ClockPort, IdGeneratorPort, ObjectStoragePort
from core.shared.domain.errors import ValidationError
from core.shared.domain.run_status import RunStatus


class CleaningService:
    def __init__(
        self,
        pipelines: PipelineRepositoryPort,
        runs: CleaningRunRepositoryPort,
        datasets: DatasetService,
        versions: DatasetVersionService,
        engine: CleaningEnginePort,
        storage: ObjectStoragePort,
        jobs: JobService,
        clock: ClockPort,
        ids: IdGeneratorPort,
    ) -> None:
        self._pipelines = pipelines
        self._runs = runs
        self._datasets = datasets
        self._versions = versions
        self._engine = engine
        self._storage = storage
        self._jobs = jobs
        self._clock = clock
        self._ids = ids

    async def create_pipeline(
        self, actor: Principal, name: str, dataset_id: UUID, steps: Sequence[CleaningStep]
    ) -> CleaningPipeline:
        actor.require_role(*WRITER_ROLES)
        clean_name = name.strip()
        if not clean_name:
            raise ValidationError("Pipeline name must not be blank")
        await self._datasets.get_dataset(dataset_id)
        if await self._pipelines.get_by_name(dataset_id, clean_name) is not None:
            raise DuplicatePipelineError(clean_name)
        now = self._clock.now()
        return await self._pipelines.add(
            CleaningPipeline(
                id=self._ids.new_id(),
                name=clean_name,
                dataset_id=dataset_id,
                steps=tuple(steps),
                created_by=actor.user_id,
                created_at=now,
                updated_at=now,
            )
        )

    async def list_pipelines(self, dataset_id: UUID | None = None) -> list[CleaningPipeline]:
        return await self._pipelines.list(dataset_id)

    async def get_pipeline(self, pipeline_id: UUID) -> CleaningPipeline:
        pipeline = await self._pipelines.get(pipeline_id)
        if pipeline is None:
            raise PipelineNotFoundError(pipeline_id)
        return pipeline

    async def start_run(
        self, actor: Principal, pipeline_id: UUID, dataset_version_id: UUID
    ) -> CleaningRun:
        actor.require_role(*WRITER_ROLES)
        pipeline = await self.get_pipeline(pipeline_id)
        version = await self._versions.get_version(dataset_version_id)
        if version.dataset_id != pipeline.dataset_id:
            raise ValidationError("The dataset version does not belong to the pipeline's dataset")
        run_id = self._ids.new_id()
        job = await self._jobs.create(
            JobType.CLEANING,
            {
                "run_id": str(run_id),
                "pipeline_id": str(pipeline_id),
                "dataset_version_id": str(dataset_version_id),
            },
            actor.user_id,
        )
        now = self._clock.now()
        run = await self._runs.add(
            CleaningRun(
                id=run_id,
                pipeline_id=pipeline_id,
                input_version_id=dataset_version_id,
                output_version_id=None,
                job_id=job.id,
                status=RunStatus.QUEUED,
                quality_report=None,
                error=None,
                created_by=actor.user_id,
                created_at=now,
                updated_at=now,
            )
        )
        try:
            await self._jobs.enqueue(job)
        except Exception as exc:
            await self._runs.update(run.fail(f"enqueue failed: {exc}", self._clock.now()))
            raise
        return run

    async def execute(self, job_id: UUID) -> None:
        """Called by the worker processor: clean, check the contract, register a new version."""
        run = await self._runs.get_by_job_id(job_id)
        if run is None:
            raise CleaningRunNotFoundError(job_id)
        await self._jobs.mark_running(job_id)
        run = await self._runs.update(run.start(self._clock.now()))
        try:
            pipeline = await self.get_pipeline(run.pipeline_id)
            source = await self._versions.get_version(run.input_version_id)
            outcome = await self._engine.run(await self._versions.read_data(source), pipeline.steps)
            await self._jobs.update_progress(job_id, 70, "steps applied, contract checked")
            report = outcome.report.to_dict()
            version_id = self._ids.new_id()
            await self._storage.upload(
                StoragePath.quality_report(source.dataset_id, version_id).value,
                json.dumps(report).encode(),
                content_type="application/json",
            )
            version = await self._versions.register_version(
                dataset_id=source.dataset_id,
                version_id=version_id,
                parquet=outcome.parquet,
                schema=outcome.schema,
                row_count=outcome.row_count,
                stage=DatasetStage.CLEANED,
                parent_version_id=source.id,
                quality_report=report,
                storage_path=StoragePath.clean_version(source.dataset_id, version_id),
            )
        except Exception as exc:
            await self._runs.update(run.fail(str(exc), self._clock.now()))
            await self._jobs.mark_failed(job_id, str(exc))
            return
        await self._runs.update(run.succeed(version.id, report, self._clock.now()))
        await self._jobs.mark_succeeded(
            job_id,
            {
                "run_id": str(run.id),
                "dataset_id": str(source.dataset_id),
                "dataset_version_id": str(version.id),
                "row_count": version.row_count,
                "quality_passed": report["passed"],
            },
        )

    async def list_runs(self) -> list[CleaningRun]:
        return await self._runs.list()

    async def get_run(self, run_id: UUID) -> CleaningRun:
        run = await self._runs.get(run_id)
        if run is None:
            raise CleaningRunNotFoundError(run_id)
        return run
