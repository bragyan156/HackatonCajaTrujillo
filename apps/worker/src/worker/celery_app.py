"""The Celery app, built from the same typed ``Settings`` as the api.

``celery -A worker.celery_app:celery_app worker`` starts a worker.
"""

from celery import Celery

from core.config import Settings
from worker.schedules import BEAT_SCHEDULE

PROCESSOR_MODULES = [
    "worker.processors.extraction_processor",
    "worker.processors.cleaning_processor",
    "worker.processors.training_processor",
    "worker.processors.batch_inference_processor",
    "worker.processors.image_extraction_processor",
    "worker.processors.maintenance_processor",
]


def create_celery_app(settings: Settings | None = None) -> Celery:
    settings = settings or Settings()
    app = Celery(
        "worker",
        broker=settings.celery_broker_url,
        backend=settings.celery_result_backend,
        include=PROCESSOR_MODULES,
    )
    app.conf.update(
        task_serializer="json",
        result_serializer="json",
        accept_content=["json"],
        timezone="UTC",
        enable_utc=True,
        task_acks_late=True,
        worker_prefetch_multiplier=1,
        beat_schedule=BEAT_SCHEDULE,
    )
    return app


celery_app = create_celery_app()
