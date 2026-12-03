from typing import Any
from uuid import UUID

from pydantic import BaseModel, Field


class PredictIn(BaseModel):
    model_id: UUID
    rows: list[dict[str, Any]] = Field(min_length=1)


class PredictOut(BaseModel):
    predictions: list[Any]
    model_version: int


class BatchStartIn(BaseModel):
    model_id: UUID
    dataset_version_id: UUID
