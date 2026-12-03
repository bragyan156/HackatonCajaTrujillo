from collections.abc import Mapping
from typing import Any, Protocol
from uuid import UUID

from core.modules.source.domain.entities import Source, SourceType


class SourceRepositoryPort(Protocol):
    async def add(self, source: Source) -> Source: ...

    async def get(self, source_id: UUID) -> Source | None: ...

    async def get_by_name(self, name: str) -> Source | None: ...

    async def list(self) -> list[Source]: ...


class SecretCipherPort(Protocol):
    """Encrypts source credentials at rest."""

    def encrypt(self, secret: Mapping[str, Any]) -> str: ...

    def decrypt(self, token: str) -> dict[str, Any]: ...


class SourceConnectorPort(Protocol):
    """One adapter per source type. ``fetch_csv`` returns the extracted table as CSV bytes."""

    source_type: SourceType

    async def fetch_csv(
        self, config: Mapping[str, Any], credentials: Mapping[str, Any]
    ) -> bytes: ...
