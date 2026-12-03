from api.modules.extraction.schemas import ExtractionRunOut, ExtractionStartIn
from api.modules.job.schemas import JobAcceptedOut
from api.schemas import DataResponse
from core.modules.auth import Principal
from core.modules.extraction import ExtractionService


async def list_extractions(service: ExtractionService) -> DataResponse[list[ExtractionRunOut]]:
    return DataResponse(data=[ExtractionRunOut.from_domain(r) for r in await service.list_runs()])


async def start_extraction(
    service: ExtractionService, actor: Principal, body: ExtractionStartIn
) -> DataResponse[JobAcceptedOut]:
    run = await service.start(actor, body.source_id, body.dataset_id)
    assert run.job_id is not None
    return DataResponse(data=JobAcceptedOut(job_id=run.job_id))
