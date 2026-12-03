import importlib
from typing import cast

from core.config import Settings
from core.shared.application.ports import JobQueuePort
from core.shared.infrastructure.queue.inline import InlineJobQueue


def build_job_queue(settings: Settings) -> JobQueuePort:
    """Pick the ``JobQueuePort`` adapter named by ``JOB_QUEUE_BACKEND``.

    To add a backend (for example pgmq), implement ``JobQueuePort`` and add a branch here.
    """
    if settings.job_queue_backend == "inline":
        return InlineJobQueue()
    if settings.job_queue_backend == "celery":
        try:
            module = importlib.import_module("core.shared.infrastructure.queue.celery_queue")
        except ModuleNotFoundError as exc:
            raise RuntimeError(
                "JOB_QUEUE_BACKEND=celery needs the Celery adapter "
                "(core.shared.infrastructure.queue.celery_queue.CeleryJobQueue)"
            ) from exc
        return cast(JobQueuePort, module.CeleryJobQueue(settings))
    raise RuntimeError(f"Unknown JOB_QUEUE_BACKEND: {settings.job_queue_backend}")
