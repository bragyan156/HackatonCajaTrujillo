from collections.abc import Mapping
from typing import Any, Protocol
from uuid import UUID


class JobQueuePort(Protocol):
    """Hands a tracked job to a background executor (Celery today, anything later)."""

    async def enqueue(self, job_type: str, job_id: UUID, payload: Mapping[str, Any]) -> None: ...
