from uuid import UUID

import pytest

from core.modules.auth.domain.entities import Principal
from core.modules.dataset.application.services.dataset_service import DatasetService
from core.modules.dataset.application.services.dataset_version_service import (
    DatasetVersionService,
)
from core.modules.dataset.domain.entities import Dataset
from core.modules.dataset.domain.errors import DatasetNotFoundError, DatasetVersionNotFoundError
from core.modules.dataset.domain.value_objects import Checksum, DatasetStage
from core.shared.domain.errors import ForbiddenError, NotFoundError, ValidationError
from core.testing import (
    FakeTabularFile,
    FixedClock,
    InMemoryDatasetRepository,
    InMemoryDatasetVersionRepository,
    InMemoryObjectStorage,
    SequentialIds,
)

CSV = b"id,name\n1,ann\n2,bob\n"


class Env:
    def __init__(self, clock: FixedClock, ids: SequentialIds) -> None:
        self.versions = InMemoryDatasetVersionRepository()
        self.datasets = InMemoryDatasetRepository(self.versions)
        self.storage = InMemoryObjectStorage()
        self.datasets_service = DatasetService(self.datasets, self.versions, clock, ids)
        self.service = DatasetVersionService(
            self.datasets, self.versions, self.storage, FakeTabularFile(), clock, ids
        )

    async def dataset(self, actor: Principal) -> Dataset:
        return await self.datasets_service.create_dataset(actor, "Sales")

    async def upload(self, dataset: Dataset, actor: Principal, csv: bytes = CSV) -> str:
        signed = await self.service.request_upload_url(actor, dataset.id, "data.csv")
        await self.storage.upload(signed.path, csv)
        return signed.path


@pytest.fixture
def env(clock: FixedClock, ids: SequentialIds) -> Env:
    return Env(clock, ids)


async def test_upload_url_targets_the_raw_uploads_prefix(env: Env, analyst: Principal) -> None:
    dataset = await env.dataset(analyst)
    signed = await env.service.request_upload_url(analyst, dataset.id, "Data.CSV")
    assert signed.path.startswith(f"raw/{dataset.id}/uploads/")
    assert signed.path.endswith(".csv")
    assert signed.signed_url and signed.token


async def test_only_csv_files_get_an_upload_url(env: Env, analyst: Principal) -> None:
    dataset = await env.dataset(analyst)
    with pytest.raises(ValidationError):
        await env.service.request_upload_url(analyst, dataset.id, "data.xlsx")


async def test_viewer_cannot_request_upload_url_or_create_versions(
    env: Env, analyst: Principal, viewer: Principal
) -> None:
    dataset = await env.dataset(analyst)
    with pytest.raises(ForbiddenError):
        await env.service.request_upload_url(viewer, dataset.id, "a.csv")
    path = await env.upload(dataset, analyst)
    with pytest.raises(ForbiddenError):
        await env.service.create_version_from_upload(viewer, dataset.id, path)


async def test_upload_url_for_unknown_dataset_is_not_found(env: Env, analyst: Principal) -> None:
    with pytest.raises(DatasetNotFoundError):
        await env.service.request_upload_url(analyst, UUID(int=404), "a.csv")


async def test_create_version_stores_parquet_and_records_metadata(
    env: Env, analyst: Principal
) -> None:
    dataset = await env.dataset(analyst)
    path = await env.upload(dataset, analyst)
    version = await env.service.create_version_from_upload(analyst, dataset.id, path)

    assert version.version == 1
    assert version.stage is DatasetStage.RAW
    assert version.parent_version_id is None
    assert version.row_count == 2
    assert [c.name for c in version.schema_snapshot.columns] == ["id", "name"]
    assert version.storage_path.value == f"raw/{dataset.id}/{version.id}.parquet"
    stored = await env.storage.download(version.storage_path.value)
    assert version.checksum == Checksum.of(stored)


async def test_versions_are_numbered_per_dataset_and_latest_is_reflected(
    env: Env, analyst: Principal
) -> None:
    dataset = await env.dataset(analyst)
    first = await env.service.create_version_from_upload(
        analyst, dataset.id, await env.upload(dataset, analyst)
    )
    second = await env.service.create_version_from_upload(
        analyst, dataset.id, await env.upload(dataset, analyst)
    )
    assert (first.version, second.version) == (1, 2)
    detail = await env.datasets_service.get_dataset_detail(dataset.id)
    assert [v.version for v in detail.versions] == [2, 1]
    assert detail.dataset.latest_version == 2


async def test_missing_or_foreign_upload_is_rejected(env: Env, analyst: Principal) -> None:
    dataset = await env.dataset(analyst)
    with pytest.raises(NotFoundError):
        await env.service.create_version_from_upload(
            analyst, dataset.id, f"raw/{dataset.id}/uploads/{UUID(int=5)}.csv"
        )
    with pytest.raises(ValidationError):
        await env.service.create_version_from_upload(
            analyst, dataset.id, f"raw/{UUID(int=77)}/uploads/{UUID(int=5)}.csv"
        )
    with pytest.raises(ValidationError):
        await env.service.create_version_from_upload(
            analyst, dataset.id, f"raw/{dataset.id}/uploads/{UUID(int=5)}.txt"
        )


async def test_preview_returns_columns_and_limited_rows(env: Env, analyst: Principal) -> None:
    dataset = await env.dataset(analyst)
    version = await env.service.create_version_from_upload(
        analyst, dataset.id, await env.upload(dataset, analyst)
    )
    preview = await env.service.preview(dataset.id, version.id, limit=1)
    assert preview.columns == ("id", "name")
    assert len(preview.rows) == 1


@pytest.mark.parametrize("limit", [0, 501])
async def test_preview_limit_must_be_between_1_and_500(
    env: Env, analyst: Principal, limit: int
) -> None:
    dataset = await env.dataset(analyst)
    version = await env.service.create_version_from_upload(
        analyst, dataset.id, await env.upload(dataset, analyst)
    )
    with pytest.raises(ValidationError):
        await env.service.preview(dataset.id, version.id, limit=limit)


async def test_preview_and_diff_reject_versions_of_another_dataset(
    env: Env, analyst: Principal
) -> None:
    dataset = await env.dataset(analyst)
    version = await env.service.create_version_from_upload(
        analyst, dataset.id, await env.upload(dataset, analyst)
    )
    other = await env.datasets_service.create_dataset(analyst, "Other")
    with pytest.raises(DatasetVersionNotFoundError):
        await env.service.preview(other.id, version.id)
    with pytest.raises(DatasetVersionNotFoundError):
        await env.service.diff(other.id, version.id, version.id)


async def test_diff_between_two_versions(env: Env, analyst: Principal) -> None:
    dataset = await env.dataset(analyst)
    v1 = await env.service.create_version_from_upload(
        analyst, dataset.id, await env.upload(dataset, analyst)
    )
    v2 = await env.service.create_version_from_upload(
        analyst,
        dataset.id,
        await env.upload(dataset, analyst, b"id,name,age\n1,ann,3\n2,bob,4\n3,cy,5\n"),
    )
    diff = await env.service.diff(dataset.id, v1.id, v2.id)
    assert [c.name for c in diff.added_columns] == ["age"]
    assert diff.row_count_delta == 1
