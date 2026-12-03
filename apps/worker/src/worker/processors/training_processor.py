"""Celery task for `training` jobs. It only calls the core service; all logic lives in core."""

from typing import Any
from uuid import UUID

from core.container import Container
from core.shared.infrastructure.queue.task_names import TASK_NAMES
from worker.celery_app import celery_app
from worker.runtime import run_with_container


@celery_app.task(name=TASK_NAMES["training"])
def process_training(job_id: str, payload: dict[str, Any] | None = None) -> None:
    async def work(container: Container) -> None:
        await container.training_service.execute(UUID(job_id))

    run_with_container(work)
