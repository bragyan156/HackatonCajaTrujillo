from collections.abc import Mapping
from typing import Any
from uuid import UUID

from core.modules.auth.domain.entities import Principal
from core.modules.source.application.ports import (
    SecretCipherPort,
    SourceConnectorPort,
    SourceRepositoryPort,
)
from core.modules.source.domain.entities import Source, SourceType
from core.modules.source.domain.errors import (
    ConnectorNotImplementedError,
    DuplicateSourceError,
    SourceNotFoundError,
)
from core.modules.user.domain.value_objects import WRITER_ROLES
from core.shared.application.ports import ClockPort, IdGeneratorPort
from core.shared.domain.errors import ValidationError


class SourceService:
    def __init__(
        self,
        sources: SourceRepositoryPort,
        cipher: SecretCipherPort,
        connectors: Mapping[SourceType, SourceConnectorPort],
        clock: ClockPort,
        ids: IdGeneratorPort,
    ) -> None:
        self._sources = sources
        self._cipher = cipher
        self._connectors = connectors
        self._clock = clock
        self._ids = ids

    async def create_source(
        self,
        actor: Principal,
        name: str,
        source_type: SourceType,
        config: Mapping[str, Any],
        credentials: Mapping[str, Any] | None = None,
    ) -> Source:
        actor.require_role(*WRITER_ROLES)
        clean_name = name.strip()
        if not clean_name:
            raise ValidationError("Source name must not be blank")
        if await self._sources.get_by_name(clean_name) is not None:
            raise DuplicateSourceError(clean_name)
        now = self._clock.now()
        return await self._sources.add(
            Source(
                id=self._ids.new_id(),
                name=clean_name,
                type=source_type,
                config=dict(config),
                credentials_encrypted=self._cipher.encrypt(credentials) if credentials else None,
                created_by=actor.user_id,
                created_at=now,
                updated_at=now,
            )
        )

    async def list_sources(self) -> list[Source]:
        return await self._sources.list()

    async def get_source(self, source_id: UUID) -> Source:
        source = await self._sources.get(source_id)
        if source is None:
            raise SourceNotFoundError(source_id)
        return source

    async def fetch_csv(self, source_id: UUID) -> bytes:
        """Pull the source's data through its connector (decrypting credentials in memory)."""
        source = await self.get_source(source_id)
        connector = self._connectors.get(source.type)
        if connector is None:
            raise ConnectorNotImplementedError(f"No connector for {source.type.value} sources")
        credentials = (
            self._cipher.decrypt(source.credentials_encrypted)
            if source.credentials_encrypted
            else {}
        )
        return await connector.fetch_csv(source.config, credentials)
