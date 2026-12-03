from datetime import datetime
from typing import Any, Literal
from uuid import UUID

from pydantic import BaseModel, Field

from core.modules.cleaning import CleaningPipeline, CleaningRun, CleaningStep, StepType

StepTypeName = Literal["dedupe", "null_strategy", "cast", "outlier", "normalize"]
RunStatusName = Literal["queued", "running", "succeeded", "failed"]


class CleaningStepDto(BaseModel):
    type: StepTypeName
    params: dict[str, Any] = Field(default_factory=dict)


class PipelineCreateIn(BaseModel):
    name: str = Field(min_length=1, max_length=200)
    dataset_id: UUID
    steps: list[CleaningStepDto]


class CleaningRunStartIn(BaseModel):
    pipeline_id: UUID
    dataset_version_id: UUID


class CleaningPipelineOut(BaseModel):
    id: UUID
    name: str
    dataset_id: UUID
    steps: list[CleaningStepDto]
    created_by: UUID | None
    created_at: datetime
    updated_at: datetime

    @classmethod
    def from_domain(cls, pipeline: CleaningPipeline) -> "CleaningPipelineOut":
        return cls(
            id=pipeline.id,
            name=pipeline.name,
            dataset_id=pipeline.dataset_id,
            steps=[
                CleaningStepDto(type=s.type.value, params=dict(s.params)) for s in pipeline.steps
            ],
            created_by=pipeline.created_by,
            created_at=pipeline.created_at,
            updated_at=pipeline.updated_at,
        )


class CleaningRunOut(BaseModel):
    id: UUID
    pipeline_id: UUID
    input_version_id: UUID
    output_version_id: UUID | None
    job_id: UUID | None
    status: RunStatusName
    quality_report: dict[str, Any] | None
    error: str | None
    created_at: datetime
    updated_at: datetime

    @classmethod
    def from_domain(cls, run: CleaningRun) -> "CleaningRunOut":
        return cls(
            id=run.id,
            pipeline_id=run.pipeline_id,
            input_version_id=run.input_version_id,
            output_version_id=run.output_version_id,
            job_id=run.job_id,
            status=run.status.value,
            quality_report=dict(run.quality_report) if run.quality_report else None,
            error=run.error,
            created_at=run.created_at,
            updated_at=run.updated_at,
        )


def to_steps(steps: list[CleaningStepDto]) -> list[CleaningStep]:
    return [CleaningStep(StepType(s.type), s.params) for s in steps]
