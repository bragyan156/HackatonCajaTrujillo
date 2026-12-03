from collections.abc import Mapping
from dataclasses import dataclass
from datetime import datetime
from enum import StrEnum
from typing import Any
from uuid import UUID


class SourceType(StrEnum):
    API = "api"
    FILE = "file"
    DATABASE = "database"
    SCRAPING = "scraping"


@dataclass(frozen=True, slots=True)
class Source:
    """A registered data source. ``credentials_encrypted`` is an opaque ciphertext."""

    id: UUID
    name: str
    type: SourceType
    config: Mapping[str, Any]
    credentials_encrypted: str | None
    created_by: UUID | None
    created_at: datetime
    updated_at: datetime

    @property
    def has_credentials(self) -> bool:
        return self.credentials_encrypted is not None
