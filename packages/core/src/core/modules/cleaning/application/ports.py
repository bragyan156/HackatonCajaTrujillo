from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from typing import Any, Protocol
from uuid import UUID

from core.modules.cleaning.domain.entities import (
    CleaningPipeline,
    CleaningRun,
    CleaningStep,
    QualityReport,
    StepType,
)
from core.modules.dataset.domain.value_objects import SchemaSnapshot


class PipelineRepositoryPort(Protocol):
    async def add(self, pipeline: CleaningPipeline) -> CleaningPipeline: ...

    async def get(self, pipeline_id: UUID) -> CleaningPipeline | None: ...

    async def get_by_name(self, dataset_id: UUID, name: str) -> CleaningPipeline | None: ...

    async def list(self, dataset_id: UUID | None = None) -> list[CleaningPipeline]: ...


class CleaningRunRepositoryPort(Protocol):
    async def add(self, run: CleaningRun) -> CleaningRun: ...

    async def get(self, run_id: UUID) -> CleaningRun | None: ...

    async def get_by_job_id(self, job_id: UUID) -> CleaningRun | None: ...

    async def update(self, run: CleaningRun) -> CleaningRun: ...

    async def list(self) -> list[CleaningRun]: ...


class CleaningStepPort(Protocol):
    """One cleaning operation. The table is opaque to the application layer (a polars frame
    in the shipped adapters); steps raise ``InvalidCleaningStepError`` on bad parameters."""

    step_type: StepType

    def apply(self, table: Any, params: Mapping[str, Any]) -> Any: ...


@dataclass(frozen=True, slots=True)
class CleaningOutcome:
    parquet: bytes
    schema: SchemaSnapshot
    row_count: int
    report: QualityReport


class CleaningEnginePort(Protocol):
    """Runs ordered steps over parquet bytes, then checks the data contract."""

    async def run(self, parquet: bytes, steps: Sequence[CleaningStep]) -> CleaningOutcome: ...
