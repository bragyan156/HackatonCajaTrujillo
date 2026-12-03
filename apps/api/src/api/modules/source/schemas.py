from datetime import datetime
from typing import Any, Literal
from uuid import UUID

from pydantic import BaseModel, Field

from core.modules.source import Source

SourceTypeName = Literal["api", "file", "database", "scraping"]


class SourceCreateIn(BaseModel):
    name: str = Field(min_length=1, max_length=200)
    type: SourceTypeName
    config: dict[str, Any] = Field(default_factory=dict)
    credentials: dict[str, Any] | None = None


class SourceOut(BaseModel):
    """Credentials are write-only: only ``has_credentials`` is ever returned."""

    id: UUID
    name: str
    type: SourceTypeName
    config: dict[str, Any]
    has_credentials: bool
    created_at: datetime
    updated_at: datetime

    @classmethod
    def from_domain(cls, source: Source) -> "SourceOut":
        return cls(
            id=source.id,
            name=source.name,
            type=source.type.value,
            config=dict(source.config),
            has_credentials=source.has_credentials,
            created_at=source.created_at,
            updated_at=source.updated_at,
        )
