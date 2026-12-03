from collections.abc import Mapping
from typing import Any
from uuid import UUID

from core.modules.auth.domain.entities import Principal
from core.modules.dataset.application.services.dataset_service import DatasetService
from core.modules.dataset.application.services.dataset_version_service import (
    DatasetVersionService,
)
from core.modules.job.application.services.job_service import JobService
from core.modules.job.domain.entities import JobType
from core.modules.model_registry.application.services.model_registry_service import (
    ModelRegistryService,
)
from core.modules.training.application.ports import ModelTrainerPort, TrainingJobRepositoryPort
from core.modules.training.domain.entities import Algorithm, TrainingJob
from core.modules.training.domain.errors import (
    InvalidTrainingRequestError,
    TrainingJobNotFoundError,
)
from core.modules.user.domain.value_objects import WRITER_ROLES
from core.shared.application.ports import ClockPort, IdGeneratorPort
from core.shared.domain.run_status import RunStatus


class TrainingService:
    def __init__(
        self,
        trainings: TrainingJobRepositoryPort,
        datasets: DatasetService,
        versions: DatasetVersionService,
        trainer: ModelTrainerPort,
        registry: ModelRegistryService,
        jobs: JobService,
        clock: ClockPort,
        ids: IdGeneratorPort,
    ) -> None:
        self._trainings = trainings
        self._datasets = datasets
        self._versions = versions
        self._trainer = trainer
        self._registry = registry
        self._jobs = jobs
        self._clock = clock
        self._ids = ids

    async def start(
        self,
        actor: Principal,
        dataset_version_id: UUID,
        target_column: str,
        algorithm: Algorithm,
        hyperparameters: Mapping[str, Any],
    ) -> TrainingJob:
        actor.require_role(*WRITER_ROLES)
        version = await self._versions.get_version(dataset_version_id)
        if target_column not in {c.name for c in version.schema_snapshot.columns}:
            raise InvalidTrainingRequestError(f"Unknown target column {target_column!r}")
        training_id = self._ids.new_id()
        job = await self._jobs.create(
            JobType.TRAINING,
            {
                "training_job_id": str(training_id),
                "dataset_version_id": str(dataset_version_id),
                "target_column": target_column,
                "algorithm": algorithm.value,
            },
            actor.user_id,
        )
        now = self._clock.now()
        training = await self._trainings.add(
            TrainingJob(
                id=training_id,
                dataset_version_id=dataset_version_id,
                target_column=target_column,
                algorithm=algorithm,
                hyperparameters=dict(hyperparameters),
                job_id=job.id,
                status=RunStatus.QUEUED,
                metrics=None,
                error=None,
                created_by=actor.user_id,
                created_at=now,
                updated_at=now,
            )
        )
        try:
            await self._jobs.enqueue(job)
        except Exception as exc:
            await self._trainings.update(training.fail(f"enqueue failed: {exc}", self._clock.now()))
            raise
        return training

    async def execute(self, job_id: UUID) -> None:
        """Called by the worker processor: train, then register a staging model version."""
        training = await self._trainings.get_by_job_id(job_id)
        if training is None:
            raise TrainingJobNotFoundError(job_id)
        await self._jobs.mark_running(job_id)
        training = await self._trainings.update(training.start(self._clock.now()))
        try:
            version = await self._versions.get_version(training.dataset_version_id)
            dataset = await self._datasets.get_dataset(version.dataset_id)
            trained = await self._trainer.train(
                await self._versions.read_data(version),
                training.target_column,
                training.algorithm,
                training.hyperparameters,
            )
            await self._jobs.update_progress(job_id, 80, "model trained")
            model_version = await self._registry.register_version(
                model_name=f"{dataset.name}-{training.target_column}-{training.algorithm.value}",
                algorithm=training.algorithm.value,
                artifact=trained.artifact,
                metrics=trained.metrics,
                training_job_id=training.id,
                dataset_version_id=version.id,
                created_by=training.created_by,
            )
        except Exception as exc:
            await self._trainings.update(training.fail(str(exc), self._clock.now()))
            await self._jobs.mark_failed(job_id, str(exc))
            return
        await self._trainings.update(training.succeed(trained.metrics, self._clock.now()))
        await self._jobs.mark_succeeded(
            job_id,
            {
                "training_job_id": str(training.id),
                "model_id": str(model_version.model_id),
                "model_version": model_version.version,
                "metrics": dict(trained.metrics),
            },
        )

    async def list_training_jobs(self) -> list[TrainingJob]:
        return await self._trainings.list()

    async def get_training_job(self, training_job_id: UUID) -> TrainingJob:
        training = await self._trainings.get(training_job_id)
        if training is None:
            raise TrainingJobNotFoundError(training_job_id)
        return training
