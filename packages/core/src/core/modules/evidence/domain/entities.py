from dataclasses import dataclass, replace
from datetime import datetime
from typing import Self
from uuid import UUID

from core.modules.evidence.domain.errors import InvalidEvidenceTransitionError
from core.modules.evidence.domain.value_objects import (
    EvidenceKind,
    EvidencePath,
    EvidenceStatus,
    ExtractedData,
)


@dataclass(frozen=True, slots=True)
class Evidence:
    """An image an advisor uploaded for a client.

    A photo is only stored. A document goes through extraction, then an advisor reviews the
    extracted data (and may correct it) before confirming it; only confirmed data is reported.
    """

    id: UUID
    kind: EvidenceKind
    status: EvidenceStatus
    client_code: str
    description: str | None
    storage_path: EvidencePath
    content_type: str
    job_id: UUID | None
    extraction: ExtractedData | None
    error: str | None
    created_by: UUID | None
    reviewed_by: UUID | None
    confirmed_at: datetime | None
    created_at: datetime
    updated_at: datetime

    @classmethod
    def photo(
        cls,
        *,
        evidence_id: UUID,
        client_code: str,
        description: str | None,
        storage_path: EvidencePath,
        created_by: UUID | None,
        now: datetime,
    ) -> Self:
        return cls._new(
            evidence_id, EvidenceKind.PHOTO, EvidenceStatus.STORED, None,
            client_code, description, storage_path, created_by, now,
        )  # fmt: skip

    @classmethod
    def document(
        cls,
        *,
        evidence_id: UUID,
        client_code: str,
        description: str | None,
        storage_path: EvidencePath,
        job_id: UUID,
        created_by: UUID | None,
        now: datetime,
    ) -> Self:
        return cls._new(
            evidence_id, EvidenceKind.DOCUMENT, EvidenceStatus.QUEUED, job_id,
            client_code, description, storage_path, created_by, now,
        )  # fmt: skip

    @classmethod
    def _new(
        cls,
        evidence_id: UUID,
        kind: EvidenceKind,
        status: EvidenceStatus,
        job_id: UUID | None,
        client_code: str,
        description: str | None,
        storage_path: EvidencePath,
        created_by: UUID | None,
        now: datetime,
    ) -> Self:
        return cls(
            id=evidence_id,
            kind=kind,
            status=status,
            client_code=client_code,
            description=(description or "").strip() or None,
            storage_path=storage_path,
            content_type=storage_path.image.content_type,
            job_id=job_id,
            extraction=None,
            error=None,
            created_by=created_by,
            reviewed_by=None,
            confirmed_at=None,
            created_at=now,
            updated_at=now,
        )

    def start_extraction(self, now: datetime) -> Self:
        self._require(EvidenceStatus.QUEUED, action="start extracting")
        return replace(self, status=EvidenceStatus.EXTRACTING, updated_at=now)

    def extracted(self, data: ExtractedData, now: datetime) -> Self:
        self._require(EvidenceStatus.EXTRACTING, action="store extracted data on")
        return replace(
            self, status=EvidenceStatus.NEEDS_REVIEW, extraction=data, error=None, updated_at=now
        )

    def fail(self, error: str, now: datetime) -> Self:
        self._require(EvidenceStatus.QUEUED, EvidenceStatus.EXTRACTING, action="fail")
        return replace(self, status=EvidenceStatus.FAILED, error=error, updated_at=now)

    def correct(self, data: ExtractedData, reviewer: UUID, now: datetime) -> Self:
        """Replace the data with the advisor's version. Allowed after a failed extraction too,
        so an advisor can type in what the extractor could not read."""
        self._require(EvidenceStatus.NEEDS_REVIEW, EvidenceStatus.FAILED, action="correct")
        return replace(
            self,
            status=EvidenceStatus.NEEDS_REVIEW,
            extraction=data,
            reviewed_by=reviewer,
            updated_at=now,
        )

    def confirm(self, reviewer: UUID, now: datetime) -> Self:
        self._require(EvidenceStatus.NEEDS_REVIEW, action="confirm")
        return replace(
            self,
            status=EvidenceStatus.CONFIRMED,
            reviewed_by=reviewer,
            confirmed_at=now,
            updated_at=now,
        )

    def _require(self, *allowed: EvidenceStatus, action: str) -> None:
        if self.kind is not EvidenceKind.DOCUMENT:
            raise InvalidEvidenceTransitionError(f"Cannot {action} a photo evidence")
        if self.status not in allowed:
            raise InvalidEvidenceTransitionError(
                f"Cannot {action} an evidence that is {self.status.value}"
            )
