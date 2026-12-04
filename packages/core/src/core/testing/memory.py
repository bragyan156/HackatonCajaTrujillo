"""In-memory fakes of the ports, shared by core and api tests. Never used in production wiring."""

from collections.abc import Mapping
from datetime import UTC, datetime
from uuid import UUID

from core.modules.auth.domain.entities import TokenClaims
from core.modules.job.domain.entities import Job, JobStatus, JobType
from core.modules.job.domain.errors import JobNotFoundError
from core.modules.user.domain.value_objects import Role
from core.shared.application.ports import SignedUpload
from core.shared.domain.errors import NotFoundError, UnauthorizedError


class FixedClock:
    def __init__(self, now: datetime | None = None) -> None:
        self._now = now or datetime(2026, 1, 1, tzinfo=UTC)

    def now(self) -> datetime:
        return self._now


class SequentialIds:
    def __init__(self, start: int = 1) -> None:
        self._next = start

    def new_id(self) -> UUID:
        value = UUID(int=self._next)
        self._next += 1
        return value


class InMemoryJobRepository:
    def __init__(self) -> None:
        self.items: dict[UUID, Job] = {}

    async def add(self, job: Job) -> Job:
        self.items[job.id] = job
        return job

    async def get(self, job_id: UUID) -> Job | None:
        return self.items.get(job_id)

    async def update(self, job: Job) -> Job:
        if job.id not in self.items:
            raise JobNotFoundError(job.id)
        self.items[job.id] = job
        return job

    async def list(
        self, job_type: JobType | None = None, status: JobStatus | None = None
    ) -> list[Job]:
        jobs = sorted(self.items.values(), key=lambda j: j.created_at, reverse=True)
        return [
            j
            for j in jobs
            if (job_type is None or j.type is job_type) and (status is None or j.status is status)
        ]


class InMemoryUserRoleRepository:
    def __init__(self) -> None:
        self.items: dict[UUID, Role] = {}

    async def get_role(self, user_id: UUID) -> Role | None:
        return self.items.get(user_id)

    async def set_role(self, user_id: UUID, role: Role) -> None:
        self.items[user_id] = role


class InMemoryObjectStorage:
    def __init__(self) -> None:
        self.objects: dict[str, bytes] = {}

    async def upload(
        self, path: str, data: bytes, *, content_type: str | None = None, upsert: bool = False
    ) -> None:
        self.objects[path] = data

    async def download(self, path: str) -> bytes:
        if path not in self.objects:
            raise NotFoundError(f"Object {path} not found")
        return self.objects[path]

    async def create_signed_upload_url(self, path: str) -> SignedUpload:
        return SignedUpload(
            path=path, signed_url=f"http://storage.test/upload/{path}?token=t", token="t"
        )

    async def create_signed_download_url(self, path: str, expires_in: int) -> str:
        if path not in self.objects:
            raise NotFoundError(f"Object {path} not found")
        return f"http://storage.test/object/{path}?expires_in={expires_in}"

    async def exists(self, path: str) -> bool:
        return path in self.objects


class FakeTokenVerifier:
    def __init__(self, tokens: Mapping[str, TokenClaims] | None = None) -> None:
        self.tokens: dict[str, TokenClaims] = dict(tokens or {})

    async def verify(self, token: str) -> TokenClaims:
        try:
            return self.tokens[token]
        except KeyError:
            raise UnauthorizedError("Invalid or expired access token") from None
