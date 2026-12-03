from uuid import UUID

import pytest

from core.modules.auth.domain.entities import Principal
from core.modules.dataset.application.services.dataset_service import DatasetService
from core.modules.dataset.domain.errors import DatasetNotFoundError
from core.shared.domain.errors import ConflictError, ForbiddenError, ValidationError
from core.testing import (
    FixedClock,
    InMemoryDatasetRepository,
    InMemoryDatasetVersionRepository,
    SequentialIds,
)


@pytest.fixture
def service(clock: FixedClock, ids: SequentialIds) -> DatasetService:
    versions = InMemoryDatasetVersionRepository()
    return DatasetService(InMemoryDatasetRepository(versions), versions, clock, ids)


async def test_analyst_creates_a_dataset(service: DatasetService, analyst: Principal) -> None:
    dataset = await service.create_dataset(analyst, "  Sales  ", "monthly")
    assert dataset.name == "Sales"
    assert dataset.description == "monthly"
    assert dataset.created_by == analyst.user_id
    assert dataset.latest_version is None


async def test_viewer_cannot_create_a_dataset(service: DatasetService, viewer: Principal) -> None:
    with pytest.raises(ForbiddenError):
        await service.create_dataset(viewer, "Sales")


async def test_duplicate_name_is_a_conflict(service: DatasetService, admin: Principal) -> None:
    await service.create_dataset(admin, "Sales")
    with pytest.raises(ConflictError) as exc:
        await service.create_dataset(admin, "Sales")
    assert exc.value.code == "conflict"


async def test_blank_name_is_invalid(service: DatasetService, admin: Principal) -> None:
    with pytest.raises(ValidationError):
        await service.create_dataset(admin, "   ")


async def test_list_and_detail(service: DatasetService, admin: Principal) -> None:
    created = await service.create_dataset(admin, "Sales")
    assert [d.id for d in await service.list_datasets()] == [created.id]
    detail = await service.get_dataset_detail(created.id)
    assert detail.dataset.id == created.id and detail.versions == ()


async def test_unknown_dataset_is_not_found(service: DatasetService) -> None:
    with pytest.raises(DatasetNotFoundError):
        await service.get_dataset_detail(UUID(int=404))
    with pytest.raises(DatasetNotFoundError):
        await service.list_versions(UUID(int=404))
