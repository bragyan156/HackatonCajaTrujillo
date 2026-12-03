import logging

from worker.celery_app import celery_app
from worker.schedules import CLEANUP_TASK_NAME

logger = logging.getLogger("worker.maintenance")


@celery_app.task(name=CLEANUP_TASK_NAME)
def cleanup_stale_jobs() -> None:
    """Placeholder for the scheduled cleanup. Currently only logs."""
    logger.info("cleanup_stale_jobs: nothing to do yet")
