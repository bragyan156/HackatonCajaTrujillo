from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, Query

from api.deps import (
    get_dataset_service,
    get_dataset_version_service,
    get_principal,
)
from api.modules.dataset import controller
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
from api.schemas import ERROR_RESPONSES, DataResponse
from core.modules.auth import Principal
from core.modules.dataset import DatasetService, DatasetVersionService

router = APIRouter(prefix="/datasets", tags=["datasets"], responses=ERROR_RESPONSES)

Datasets = Annotated[DatasetService, Depends(get_dataset_service)]
Versions = Annotated[DatasetVersionService, Depends(get_dataset_version_service)]
Actor = Annotated[Principal, Depends(get_principal)]


@router.get("", operation_id="listDatasets")
async def list_datasets(service: Datasets) -> DataResponse[list[DatasetOut]]:
    return await controller.list_datasets(service)


@router.post("", status_code=201, operation_id="createDataset")
async def create_dataset(
    body: DatasetCreateIn, service: Datasets, actor: Actor
) -> DataResponse[DatasetOut]:
    return await controller.create_dataset(service, actor, body)


@router.get("/{dataset_id}", operation_id="getDataset")
async def get_dataset(dataset_id: UUID, service: Datasets) -> DataResponse[DatasetDetailOut]:
    return await controller.get_dataset(service, dataset_id)


@router.get("/{dataset_id}/versions", operation_id="listDatasetVersions")
async def list_versions(
    dataset_id: UUID, service: Datasets
) -> DataResponse[list[DatasetVersionOut]]:
    return await controller.list_versions(service, dataset_id)


@router.post("/{dataset_id}/uploads", status_code=201, operation_id="requestDatasetUploadUrl")
async def request_upload_url(
    dataset_id: UUID, body: UploadUrlIn, service: Versions, actor: Actor
) -> DataResponse[UploadUrlOut]:
    return await controller.request_upload_url(service, actor, dataset_id, body)


@router.post("/{dataset_id}/versions", status_code=201, operation_id="createDatasetVersion")
async def create_version(
    dataset_id: UUID, body: VersionCreateIn, service: Versions, actor: Actor
) -> DataResponse[DatasetVersionOut]:
    return await controller.create_version(service, actor, dataset_id, body)


@router.get("/{dataset_id}/versions/diff", operation_id="diffDatasetVersions")
async def diff_versions(
    dataset_id: UUID,
    from_version_id: UUID,
    to_version_id: UUID,
    service: Versions,
) -> DataResponse[VersionDiffOut]:
    return await controller.diff_versions(service, dataset_id, from_version_id, to_version_id)


@router.get("/{dataset_id}/versions/{version_id}/preview", operation_id="previewDatasetVersion")
async def preview_version(
    dataset_id: UUID,
    version_id: UUID,
    service: Versions,
    limit: Annotated[int, Query(ge=1, le=500)] = 50,
) -> DataResponse[VersionPreviewOut]:
    return await controller.preview_version(service, dataset_id, version_id, limit)
