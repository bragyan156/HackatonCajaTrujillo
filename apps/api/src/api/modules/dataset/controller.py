"""Controllers parse input, call ONE service method and wrap the result in ``{data}``."""

from uuid import UUID

from api.modules.dataset.schemas import (
    DatasetCreateIn,
    DatasetDetailOut,
    DatasetOut,
    DatasetVersionOut,
    UploadUrlIn,
    UploadUrlOut,
    VersionCreateIn,
    VersionDiffOut,
    VersionPreviewOut,
)
from api.schemas import DataResponse
from core.modules.auth import Principal
from core.modules.dataset import DatasetService, DatasetVersionService


async def list_datasets(service: DatasetService) -> DataResponse[list[DatasetOut]]:
    return DataResponse(data=[DatasetOut.from_domain(d) for d in await service.list_datasets()])


async def create_dataset(
    service: DatasetService, actor: Principal, body: DatasetCreateIn
) -> DataResponse[DatasetOut]:
    dataset = await service.create_dataset(actor, body.name, body.description)
    return DataResponse(data=DatasetOut.from_domain(dataset))


async def get_dataset(service: DatasetService, dataset_id: UUID) -> DataResponse[DatasetDetailOut]:
    return DataResponse(
        data=DatasetDetailOut.from_detail(await service.get_dataset_detail(dataset_id))
    )


async def list_versions(
    service: DatasetService, dataset_id: UUID
) -> DataResponse[list[DatasetVersionOut]]:
    versions = await service.list_versions(dataset_id)
    return DataResponse(data=[DatasetVersionOut.from_domain(v) for v in versions])


async def request_upload_url(
    service: DatasetVersionService, actor: Principal, dataset_id: UUID, body: UploadUrlIn
) -> DataResponse[UploadUrlOut]:
    upload = await service.request_upload_url(actor, dataset_id, body.filename)
    return DataResponse(data=UploadUrlOut.from_domain(upload))


async def create_version(
    service: DatasetVersionService, actor: Principal, dataset_id: UUID, body: VersionCreateIn
) -> DataResponse[DatasetVersionOut]:
    version = await service.create_version_from_upload(actor, dataset_id, body.storage_path)
    return DataResponse(data=DatasetVersionOut.from_domain(version))


async def preview_version(
    service: DatasetVersionService, dataset_id: UUID, version_id: UUID, limit: int
) -> DataResponse[VersionPreviewOut]:
    preview = await service.preview(dataset_id, version_id, limit)
    return DataResponse(data=VersionPreviewOut.from_domain(preview))


async def diff_versions(
    service: DatasetVersionService, dataset_id: UUID, from_version_id: UUID, to_version_id: UUID
) -> DataResponse[VersionDiffOut]:
    diff = await service.diff(dataset_id, from_version_id, to_version_id)
    return DataResponse(data=VersionDiffOut.from_domain(diff))
