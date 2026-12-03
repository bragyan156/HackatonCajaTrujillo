from uuid import UUID

from core.modules.auth.domain.entities import Principal
from core.modules.dataset.application.services.dataset_service import DatasetService
from core.modules.dataset.application.services.dataset_version_service import (
    DatasetVersionService,
)
from core.modules.dataset.domain.value_objects import StoragePath
from core.modules.extraction.application.ports import ExtractionRunRepositoryPort
from core.modules.extraction.domain.entities import ExtractionRun
from core.modules.extraction.domain.errors import ExtractionRunNotFoundError
from core.modules.job.application.services.job_service import JobService
from core.modules.job.domain.entities import JobType
from core.modules.source.application.services.source_service import SourceService
from core.modules.user.domain.value_objects import WRITER_ROLES
from core.shared.application.ports import ClockPort, IdGeneratorPort
from core.shared.domain.run_status import RunStatus


class ExtractionService:
    def __init__(
        self,
        runs: ExtractionRunRepositoryPort,
        sources: SourceService,
        datasets: DatasetService,
        versions: DatasetVersionService,
        jobs: JobService,
        clock: ClockPort,
        ids: IdGeneratorPort,
    ) -> None:
        self._runs = runs
        self._sources = sources
        self._datasets = datasets
        self._versions = versions
        self._jobs = jobs
        self._clock = clock
        self._ids = ids

    async def start(self, actor: Principal, source_id: UUID, dataset_id: UUID) -> ExtractionRun:
        """Create the run and its job, then enqueue. The request never extracts anything."""
        actor.require_role(*WRITER_ROLES)
        await self._sources.get_source(source_id)
        await self._datasets.get_dataset(dataset_id)
        run_id = self._ids.new_id()
        job = await self._jobs.create(
            JobType.EXTRACTION,
            {"run_id": str(run_id), "source_id": str(source_id), "dataset_id": str(dataset_id)},
            actor.user_id,
        )
        now = self._clock.now()
        run = await self._runs.add(
            ExtractionRun(
                id=run_id,
                source_id=source_id,
                dataset_id=dataset_id,
                job_id=job.id,
                dataset_version_id=None,
                status=RunStatus.QUEUED,
                row_count=None,
                error=None,
                started_at=None,
                finished_at=None,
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
        """Called by the worker processor. Failures are recorded on the run and the job."""
        run = await self._runs.get_by_job_id(job_id)
        if run is None:
            raise ExtractionRunNotFoundError(job_id)
        await self._jobs.mark_running(job_id)
        run = await self._runs.update(run.start(self._clock.now()))
        try:
            csv = await self._sources.fetch_csv(run.source_id)
            await self._jobs.update_progress(job_id, 50, "source fetched")
            version = await self._versions.register_csv(
                run.dataset_id,
                csv,
                storage_path=StoragePath.extraction_output(run.dataset_id, run.id),
            )
        except Exception as exc:
            await self._runs.update(run.fail(str(exc), self._clock.now()))
            await self._jobs.mark_failed(job_id, str(exc))
            return
        await self._runs.update(run.succeed(version.id, version.row_count, self._clock.now()))
        await self._jobs.mark_succeeded(
            job_id,
            {
                "run_id": str(run.id),
                "dataset_id": str(run.dataset_id),
                "dataset_version_id": str(version.id),
                "row_count": version.row_count,
            },
        )

    async def list_runs(self) -> list[ExtractionRun]:
        return await self._runs.list()

    async def get_run(self, run_id: UUID) -> ExtractionRun:
        run = await self._runs.get(run_id)
        if run is None:
            raise ExtractionRunNotFoundError(run_id)
        return run
