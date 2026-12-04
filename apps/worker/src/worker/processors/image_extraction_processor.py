"""Celery task for `image_extraction` jobs. It only calls the core service."""

from typing import Any
from uuid import UUID

from core.container import Container
from core.shared.infrastructure.queue.task_names import TASK_NAMES
from worker.celery_app import celery_app
from worker.runtime import run_with_container


@celery_app.task(name=TASK_NAMES["image_extraction"])
def process_image_extraction(job_id: str, payload: dict[str, Any] | None = None) -> None:
    async def work(container: Container) -> None:
        await container.evidence_service.execute_extraction(UUID(job_id))

    run_with_container(work)
