"""In-memory fakes of the ports, shared by core and api tests. Never used in production wiring."""

import csv
import io
import json
from collections.abc import Mapping
from dataclasses import replace
from datetime import UTC, datetime
from uuid import UUID

from core.modules.auth.domain.entities import TokenClaims
from core.modules.dataset.application.ports import ParquetConversion, TablePreview
from core.modules.dataset.domain.entities import Dataset, DatasetVersion
from core.modules.dataset.domain.errors import DuplicateDatasetError, InvalidTabularFileError
from core.modules.dataset.domain.value_objects import ColumnSchema, SchemaSnapshot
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


class InMemoryDatasetVersionRepository:
    def __init__(self) -> None:
        self.items: dict[UUID, DatasetVersion] = {}

    async def add(self, version: DatasetVersion) -> DatasetVersion:
        self.items[version.id] = version
        return version

    async def get(self, version_id: UUID) -> DatasetVersion | None:
        return self.items.get(version_id)

    async def list_for_dataset(self, dataset_id: UUID) -> list[DatasetVersion]:
        found = [v for v in self.items.values() if v.dataset_id == dataset_id]
        return sorted(found, key=lambda v: v.version, reverse=True)

    async def next_version_number(self, dataset_id: UUID) -> int:
        return (
            max((v.version for v in self.items.values() if v.dataset_id == dataset_id), default=0)
            + 1
        )


class InMemoryDatasetRepository:
    def __init__(self, versions: InMemoryDatasetVersionRepository) -> None:
        self.items: dict[UUID, Dataset] = {}
        self._versions = versions

    def _with_latest(self, dataset: Dataset) -> Dataset:
        numbers = [v.version for v in self._versions.items.values() if v.dataset_id == dataset.id]
        return replace(dataset, latest_version=max(numbers, default=None))

    async def add(self, dataset: Dataset) -> Dataset:
        if any(d.name == dataset.name for d in self.items.values()):
            raise DuplicateDatasetError(dataset.name)
        self.items[dataset.id] = dataset
        return dataset

    async def get(self, dataset_id: UUID) -> Dataset | None:
        found = self.items.get(dataset_id)
        return self._with_latest(found) if found else None

    async def get_by_name(self, name: str) -> Dataset | None:
        found = next((d for d in self.items.values() if d.name == name), None)
        return self._with_latest(found) if found else None

    async def list(self) -> list[Dataset]:
        ordered = sorted(self.items.values(), key=lambda d: d.created_at, reverse=True)
        return [self._with_latest(d) for d in ordered]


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


class FakeTabularFile:
    """CSV parsing with the stdlib. The 'parquet' payload is JSON, which is enough for tests."""

    async def csv_to_parquet(self, csv_bytes: bytes) -> ParquetConversion:
        try:
            rows = list(csv.DictReader(io.StringIO(csv_bytes.decode("utf-8"))))
            columns = list(rows[0].keys()) if rows else []
        except (UnicodeDecodeError, csv.Error) as exc:
            raise InvalidTabularFileError("Could not read the CSV file") from exc
        if not columns:
            raise InvalidTabularFileError("The CSV file has no columns")
        payload = json.dumps({"columns": columns, "rows": rows}).encode()
        schema = SchemaSnapshot(tuple(ColumnSchema(c, "String", False) for c in columns))
        return ParquetConversion(parquet=payload, schema=schema, row_count=len(rows))

    async def preview(self, parquet: bytes, limit: int) -> TablePreview:
        data = json.loads(parquet)
        return TablePreview(columns=tuple(data["columns"]), rows=data["rows"][:limit])


class FakeTokenVerifier:
    def __init__(self, tokens: Mapping[str, TokenClaims] | None = None) -> None:
        self.tokens: dict[str, TokenClaims] = dict(tokens or {})

    async def verify(self, token: str) -> TokenClaims:
        try:
            return self.tokens[token]
        except KeyError:
            raise UnauthorizedError("Invalid or expired access token") from None
