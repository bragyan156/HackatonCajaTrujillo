from enum import StrEnum


class RunStatus(StrEnum):
    """Lifecycle shared by extraction, cleaning, training and batch-inference run records."""

    QUEUED = "queued"
    RUNNING = "running"
    SUCCEEDED = "succeeded"
    FAILED = "failed"
