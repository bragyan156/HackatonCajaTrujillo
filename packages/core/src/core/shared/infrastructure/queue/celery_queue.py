import asyncio
from collections.abc import Mapping
from typing import Any
from uuid import UUID

from celery import Celery

from core.config import Settings
from core.shared.infrastructure.queue.task_names import TASK_NAMES


class CeleryJobQueue:
    """``JobQueuePort`` over Celery. Sends tasks by name so core never imports the worker."""

    def __init__(self, settings: Settings, app: Celery | None = None) -> None:
        self._app = app or Celery(
            "core-producer",
            broker=settings.celery_broker_url,
            backend=settings.celery_result_backend,
        )

    async def enqueue(self, job_type: str, job_id: UUID, payload: Mapping[str, Any]) -> None:
        name = TASK_NAMES.get(job_type)
        if name is None:
            raise ValueError(f"No Celery task registered for job type {job_type!r}")
        await asyncio.to_thread(
            self._app.send_task, name, kwargs={"job_id": str(job_id), "payload": dict(payload)}
        )
