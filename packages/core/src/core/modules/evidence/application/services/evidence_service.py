from uuid import UUID

from core.modules.auth.domain.entities import Principal
from core.modules.evidence.application.ports import (
    EvidenceRepositoryPort,
    ImageDataExtractorPort,
)
from core.modules.evidence.domain.entities import Evidence
from core.modules.evidence.domain.errors import (
    EvidenceNotFoundError,
    EvidencePathInUseError,
    ImageExtractionError,
)
from core.modules.evidence.domain.services import EvidenceSummary, summarize
from core.modules.evidence.domain.value_objects import (
    MAX_IMAGE_BYTES,
    EvidenceKind,
    EvidencePath,
    ExtractedData,
    ImageFile,
    client_code,
)
from core.modules.job.application.services.job_service import JobService
from core.modules.job.domain.entities import JobType
from core.modules.user.domain.value_objects import WRITER_ROLES
from core.shared.application.ports import (
    ClockPort,
    IdGeneratorPort,
    ObjectStoragePort,
    SignedUpload,
)
from core.shared.domain.errors import NotFoundError

IMAGE_URL_TTL_SECONDS = 600


class EvidenceService:
    """Visual evidence (photos) and document images whose data is extracted and reviewed."""

    def __init__(
        self,
        evidence: EvidenceRepositoryPort,
        storage: ObjectStoragePort,
        extractor: ImageDataExtractorPort,
        jobs: JobService,
        clock: ClockPort,
        ids: IdGeneratorPort,
    ) -> None:
        self._evidence = evidence
        self._storage = storage
        self._extractor = extractor
        self._jobs = jobs
        self._clock = clock
        self._ids = ids

    async def request_upload_url(self, actor: Principal, filename: str) -> SignedUpload:
        actor.require_role(*WRITER_ROLES)
        path = EvidencePath.upload(self._ids.new_id(), ImageFile.from_filename(filename))
        return await self._storage.create_signed_upload_url(path.value)

    async def register_photo(
        self, actor: Principal, storage_path: str, client: str, description: str | None
    ) -> Evidence:
        """Option 1: keep the image as visual evidence. Nothing is extracted."""
        actor.require_role(*WRITER_ROLES)
        path = await self._uploaded(storage_path)
        return await self._evidence.add(
            Evidence.photo(
                evidence_id=self._ids.new_id(),
                client_code=client_code(client),
                description=description,
                storage_path=path,
                created_by=actor.user_id,
                now=self._clock.now(),
            )
        )

    async def register_document(
        self, actor: Principal, storage_path: str, client: str, description: str | None
    ) -> Evidence:
        """Option 2: queue the extraction of the image's data. The request extracts nothing."""
        actor.require_role(*WRITER_ROLES)
        path = await self._uploaded(storage_path)
        code = client_code(client)
        evidence_id = self._ids.new_id()
        job = await self._jobs.create(
            JobType.IMAGE_EXTRACTION, {"evidence_id": str(evidence_id)}, actor.user_id
        )
        evidence = await self._evidence.add(
            Evidence.document(
                evidence_id=evidence_id,
                client_code=code,
                description=description,
                storage_path=path,
                job_id=job.id,
                created_by=actor.user_id,
                now=self._clock.now(),
            )
        )
        try:
            await self._jobs.enqueue(job)
        except Exception as exc:
            await self._evidence.update(evidence.fail(f"enqueue failed: {exc}", self._clock.now()))
            raise
        # An inline queue may already have run the extraction.
        return await self.get(evidence_id)

    async def execute_extraction(self, job_id: UUID) -> None:
        """Called by the worker. Failures are recorded on the evidence and on the job."""
        evidence = await self._evidence.get_by_job_id(job_id)
        if evidence is None:
            raise EvidenceNotFoundError(job_id)
        await self._jobs.mark_running(job_id)
        evidence = await self._evidence.update(evidence.start_extraction(self._clock.now()))
        try:
            image = await self._storage.download(evidence.storage_path.value)
            if len(image) > MAX_IMAGE_BYTES:
                raise ImageExtractionError("The image is larger than 10 MB")
            await self._jobs.update_progress(job_id, 30, "image downloaded")
            data = await self._extractor.extract(image, evidence.content_type)
        except Exception as exc:
            await self._evidence.update(evidence.fail(str(exc), self._clock.now()))
            await self._jobs.mark_failed(job_id, str(exc))
            return
        await self._evidence.update(evidence.extracted(data, self._clock.now()))
        await self._jobs.mark_succeeded(
            job_id, {"evidence_id": str(evidence.id), "entry_count": len(data.entries)}
        )

    async def correct(self, actor: Principal, evidence_id: UUID, data: ExtractedData) -> Evidence:
        actor.require_role(*WRITER_ROLES)
        evidence = await self.get(evidence_id)
        return await self._evidence.update(evidence.correct(data, actor.user_id, self._clock.now()))

    async def confirm(self, actor: Principal, evidence_id: UUID) -> Evidence:
        actor.require_role(*WRITER_ROLES)
        evidence = await self.get(evidence_id)
        return await self._evidence.update(evidence.confirm(actor.user_id, self._clock.now()))

    async def list(
        self, *, client: str | None = None, kind: EvidenceKind | None = None
    ) -> list[Evidence]:
        code = client_code(client) if client is not None else None
        return await self._evidence.list(client_code=code, kind=kind)

    async def get(self, evidence_id: UUID) -> Evidence:
        evidence = await self._evidence.get(evidence_id)
        if evidence is None:
            raise EvidenceNotFoundError(evidence_id)
        return evidence

    async def image_url(self, evidence_id: UUID) -> str:
        evidence = await self.get(evidence_id)
        return await self._storage.create_signed_download_url(
            evidence.storage_path.value, IMAGE_URL_TTL_SECONDS
        )

    async def summary(self, *, client: str | None = None) -> EvidenceSummary:
        return summarize(await self.list(client=client))

    async def _uploaded(self, storage_path: str) -> EvidencePath:
        path = EvidencePath(storage_path)
        if not await self._storage.exists(path.value):
            raise NotFoundError(f"Uploaded image {path.value} not found")
        if await self._evidence.path_in_use(path.value):
            raise EvidencePathInUseError(path.value)
        return path
