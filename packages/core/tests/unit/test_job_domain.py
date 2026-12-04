from datetime import UTC, datetime
from uuid import UUID

import pytest

from core.modules.job.domain.entities import Job, JobStatus, JobType
from core.modules.job.domain.errors import InvalidJobTransitionError
from core.shared.domain.errors import ConflictError, ValidationError

NOW = datetime(2026, 1, 1, tzinfo=UTC)


def make_job() -> Job:
    return Job.queued(
        job_id=UUID(int=1),
        job_type=JobType.IMAGE_EXTRACTION,
        payload={"a": 1},
        created_by=None,
        now=NOW,
    )


def test_new_job_is_queued_with_zero_progress() -> None:
    job = make_job()
    assert job.status is JobStatus.QUEUED
    assert job.progress == 0
    assert job.logs == ()
    assert job.result is None


def test_queued_to_running_to_succeeded_sets_full_progress_and_result() -> None:
    job = make_job().start(NOW).with_progress(40, NOW, log="halfway").succeed({"rows": 3}, NOW)
    assert job.status is JobStatus.SUCCEEDED
    assert job.progress == 100
    assert job.logs == ("halfway",)
    assert job.result == {"rows": 3}


def test_fail_records_error_and_keeps_progress() -> None:
    job = make_job().start(NOW).with_progress(30, NOW).fail("boom", NOW)
    assert job.status is JobStatus.FAILED
    assert job.error == "boom"
    assert job.progress == 30


def test_cannot_start_twice() -> None:
    with pytest.raises(InvalidJobTransitionError) as exc:
        make_job().start(NOW).start(NOW)
    assert isinstance(exc.value, ConflictError)


def test_cannot_finish_a_job_that_never_started() -> None:
    with pytest.raises(InvalidJobTransitionError):
        make_job().succeed(None, NOW)


def test_terminal_jobs_reject_progress() -> None:
    done = make_job().start(NOW).succeed(None, NOW)
    with pytest.raises(InvalidJobTransitionError):
        done.with_progress(10, NOW)


@pytest.mark.parametrize("progress", [-1, 101])
def test_progress_must_be_between_0_and_100(progress: int) -> None:
    with pytest.raises(ValidationError):
        make_job().start(NOW).with_progress(progress, NOW)
