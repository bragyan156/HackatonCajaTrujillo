from uuid import UUID

from api.modules.job.schemas import JobOut, JobStatusName, JobTypeName
from api.schemas import DataResponse
from core.modules.job import JobService, JobStatus, JobType


async def list_jobs(
    service: JobService, job_type: JobTypeName | None, status: JobStatusName | None
) -> DataResponse[list[JobOut]]:
    jobs = await service.list(
        JobType(job_type) if job_type else None, JobStatus(status) if status else None
    )
    return DataResponse(data=[JobOut.from_domain(j) for j in jobs])


async def get_job(service: JobService, job_id: UUID) -> DataResponse[JobOut]:
    return DataResponse(data=JobOut.from_domain(await service.get(job_id)))
