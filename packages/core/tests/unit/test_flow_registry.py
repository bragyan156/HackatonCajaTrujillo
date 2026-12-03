from uuid import UUID

import pytest

from core.container import Container
from core.modules.auth.domain.entities import Principal
from core.modules.model_registry.domain.entities import ModelStage
from core.modules.model_registry.domain.errors import (
    ModelNotFoundError,
    ModelVersionNotFoundError,
    NoProductionVersionError,
)
from core.shared.domain.errors import ForbiddenError


async def register(container: Container, name: str = "m") -> UUID:
    version = await container.model_registry_service.register_version(
        model_name=name, algorithm="random_forest", artifact=b"a", metrics={"accuracy": 0.9}
    )
    return version.model_id


async def test_versions_are_numbered_per_model_start_in_staging_and_store_artifact(
    container: Container,
) -> None:
    model_id = await register(container)
    await register(container)
    detail = await container.model_registry_service.get_model(model_id)
    assert [v.version for v in detail.versions] == [2, 1]
    assert all(v.stage is ModelStage.STAGING for v in detail.versions)
    assert detail.versions[1].artifact_path == f"models/{model_id}/1/model.joblib"
    other = await register(container, "other")
    assert other != model_id
    assert len(await container.model_registry_service.list_models()) == 2


async def test_promoting_archives_the_previous_production_version(
    container: Container, analyst: Principal
) -> None:
    service = container.model_registry_service
    model_id = await register(container)
    await register(container)
    first = await service.promote(analyst, model_id, 1)
    assert first.stage is ModelStage.PRODUCTION
    await service.promote(analyst, model_id, 2)
    stages = {v.version: v.stage for v in (await service.get_model(model_id)).versions}
    assert stages == {1: ModelStage.ARCHIVED, 2: ModelStage.PRODUCTION}
    assert (await service.get_production_version(model_id)).version == 2


async def test_archive_and_missing_production(container: Container, analyst: Principal) -> None:
    service = container.model_registry_service
    model_id = await register(container)
    with pytest.raises(NoProductionVersionError):
        await service.get_production_version(model_id)
    await service.promote(analyst, model_id, 1)
    assert (await service.archive(analyst, model_id, 1)).stage is ModelStage.ARCHIVED
    with pytest.raises(NoProductionVersionError):
        await service.get_production_version(model_id)


async def test_viewer_cannot_promote_and_unknown_refs(
    container: Container, viewer: Principal, analyst: Principal
) -> None:
    model_id = await register(container)
    with pytest.raises(ForbiddenError):
        await container.model_registry_service.promote(viewer, model_id, 1)
    with pytest.raises(ModelVersionNotFoundError):
        await container.model_registry_service.promote(analyst, model_id, 9)
    with pytest.raises(ModelNotFoundError):
        await container.model_registry_service.get_model(UUID(int=404))
