from uuid import UUID

from sqlalchemy import func, select

from core.modules.evidence.domain.entities import Evidence
from core.modules.evidence.domain.value_objects import EvidenceKind
from core.modules.evidence.infrastructure.mappers import to_domain, write
from core.modules.evidence.infrastructure.persistence.sqlalchemy.models import EvidenceModel
from core.shared.infrastructure.db import SessionFactory
from core.shared.infrastructure.db.store import RunStore


class SqlAlchemyEvidenceRepository:
    def __init__(self, session_factory: SessionFactory) -> None:
        self._session_factory = session_factory
        self._store = RunStore(session_factory, EvidenceModel, to_domain, write)

    async def add(self, evidence: Evidence) -> Evidence:
        return await self._store.add(evidence)

    async def get(self, evidence_id: UUID) -> Evidence | None:
        return await self._store.get(evidence_id)

    async def get_by_job_id(self, job_id: UUID) -> Evidence | None:
        return await self._store.get_by_job_id(job_id)

    async def update(self, evidence: Evidence) -> Evidence:
        return await self._store.update_run(evidence)

    async def path_in_use(self, storage_path: str) -> bool:
        stmt = select(func.count()).where(EvidenceModel.storage_path == storage_path)
        async with self._session_factory() as session:
            return bool(await session.scalar(stmt))

    async def list(
        self, *, client_code: str | None = None, kind: EvidenceKind | None = None
    ) -> list[Evidence]:
        stmt = self._store.query().order_by(EvidenceModel.created_at.desc())
        if client_code is not None:
            stmt = stmt.where(EvidenceModel.client_code == client_code)
        if kind is not None:
            stmt = stmt.where(EvidenceModel.kind == kind.value)
        return list(await self._store.select_all(stmt))
