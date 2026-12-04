from collections.abc import Awaitable, Callable, Mapping
from typing import Any
from uuid import UUID

JobHandler = Callable[[UUID, Mapping[str, Any]], Awaitable[None]]


class InlineJobQueue:
    """Runs jobs in-process (``JOB_QUEUE_BACKEND=inline``): no worker or Redis.

    Handlers are registered per job type; ``build_container`` registers the real ones, so
    the api runs each job inside the request that enqueues it. Unhandled jobs are only
    recorded, so the job stays ``queued`` (what tests rely on).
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
