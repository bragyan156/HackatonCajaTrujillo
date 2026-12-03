from uuid import UUID

import pytest

from core.container import Container
from core.modules.auth.domain.entities import Principal
from core.modules.source.domain.entities import SourceType
from core.modules.source.domain.errors import (
    ConnectorNotImplementedError,
    DuplicateSourceError,
    SourceNotFoundError,
)
from core.shared.domain.errors import ForbiddenError


async def test_credentials_are_encrypted_at_rest(container: Container, analyst: Principal) -> None:
    source = await container.source_service.create_source(
        analyst, "crm", SourceType.API, {"url": "http://x"}, {"token": "s3cret"}
    )
    assert source.has_credentials
    assert source.credentials_encrypted is not None and "s3cret" not in source.credentials_encrypted


async def test_source_without_credentials(container: Container, analyst: Principal) -> None:
    source = await container.source_service.create_source(analyst, "f", SourceType.FILE, {})
    assert not source.has_credentials


async def test_viewer_cannot_create_and_duplicates_conflict(
    container: Container, viewer: Principal, analyst: Principal
) -> None:
    with pytest.raises(ForbiddenError):
        await container.source_service.create_source(viewer, "a", SourceType.FILE, {})
    await container.source_service.create_source(analyst, "a", SourceType.FILE, {})
    with pytest.raises(DuplicateSourceError):
        await container.source_service.create_source(analyst, "a", SourceType.FILE, {})


async def test_fetch_decrypts_credentials_for_the_connector(
    container: Container, analyst: Principal
) -> None:
    source = await container.source_service.create_source(
        analyst, "crm", SourceType.API, {"url": "u"}, {"token": "s3cret"}
    )
    csv = await container.source_service.fetch_csv(source.id)
    assert csv.startswith(b"id,")
    connector = container.source_connectors[SourceType.API]
    assert connector.received[-1] == ({"url": "u"}, {"token": "s3cret"})  # type: ignore[attr-defined]


async def test_unknown_source_and_missing_connector(
    container: Container, analyst: Principal
) -> None:
    with pytest.raises(SourceNotFoundError):
        await container.source_service.fetch_csv(UUID(int=404))
    container.source_service._connectors = {}
    source = await container.source_service.create_source(analyst, "x", SourceType.API, {})
    with pytest.raises(ConnectorNotImplementedError):
        await container.source_service.fetch_csv(source.id)
