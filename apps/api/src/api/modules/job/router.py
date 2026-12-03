from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, Query

from api.deps import get_job_service
from api.modules.job import controller
from api.modules.job.schemas import JobOut, JobStatusName, JobTypeName
from api.schemas import ERROR_RESPONSES, DataResponse
from core.modules.job import JobService

router = APIRouter(prefix="/jobs", tags=["jobs"], responses=ERROR_RESPONSES)

Jobs = Annotated[JobService, Depends(get_job_service)]


@router.get("", operation_id="listJobs")
async def list_jobs(
    service: Jobs,
    type: Annotated[JobTypeName | None, Query()] = None,
    status: Annotated[JobStatusName | None, Query()] = None,
) -> DataResponse[list[JobOut]]:
    return await controller.list_jobs(service, type, status)


@router.get("/{job_id}", operation_id="getJob")
async def get_job(job_id: UUID, service: Jobs) -> DataResponse[JobOut]:
    return await controller.get_job(service, job_id)
