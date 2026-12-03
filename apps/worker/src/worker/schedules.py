"""Celery beat schedule. Run the scheduler with ``celery -A worker.celery_app:celery_app beat``."""

from typing import Any

CLEANUP_TASK_NAME = "worker.cleanup_stale_jobs"

BEAT_SCHEDULE: dict[str, dict[str, Any]] = {
    # Placeholder: wire real maintenance (for example failing jobs stuck in "running") here.
    "cleanup-stale-jobs": {"task": CLEANUP_TASK_NAME, "schedule": 3600.0},
}
