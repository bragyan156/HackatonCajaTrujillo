"""Celery task names, shared by the producer (CeleryJobQueue) and the worker processors.

The worker registers tasks under these names; core only sends them by name, so core never
imports the worker app.
"""

TASK_NAMES: dict[str, str] = {
    "image_extraction": "worker.image_extraction",
}
