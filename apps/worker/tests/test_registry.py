from core.shared.infrastructure.queue.task_names import TASK_NAMES
from worker.celery_app import celery_app
from worker.schedules import BEAT_SCHEDULE


def test_every_job_type_has_a_task_registered_under_the_name_core_sends() -> None:
    celery_app.loader.import_default_modules()
    for job_type, name in TASK_NAMES.items():
        assert name in celery_app.tasks, job_type


def test_beat_schedule_points_at_registered_tasks() -> None:
    celery_app.loader.import_default_modules()
    for entry in BEAT_SCHEDULE.values():
        assert entry["task"] in celery_app.tasks
    assert celery_app.conf.beat_schedule == BEAT_SCHEDULE


def test_app_is_configured_for_json_only() -> None:
    assert celery_app.conf.task_serializer == "json"
    assert list(celery_app.conf.accept_content) == ["json"]
