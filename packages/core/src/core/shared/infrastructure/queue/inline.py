from collections.abc import Awaitable, Callable, Mapping
from typing import Any
from uuid import UUID

JobHandler = Callable[[UUID, Mapping[str, Any]], Awaitable[None]]


class InlineJobQueue:
    """Runs jobs in-process. For tests and local dev only (``JOB_QUEUE_BACKEND=inline``).

    Handlers are registered per job type. Unhandled jobs are only recorded, so the job stays
    ``queued``, which is what a worker-less environment looks like.
    """

    def __init__(self) -> None:
        self._handlers: dict[str, JobHandler] = {}
        self.enqueued: list[tuple[str, UUID, Mapping[str, Any]]] = []

    def register(self, job_type: str, handler: JobHandler) -> None:
        self._handlers[job_type] = handler

    async def enqueue(self, job_type: str, job_id: UUID, payload: Mapping[str, Any]) -> None:
        self.enqueued.append((job_type, job_id, payload))
        handler = self._handlers.get(job_type)
        if handler is not None:
            await handler(job_id, payload)
