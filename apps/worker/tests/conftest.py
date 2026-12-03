from collections.abc import Iterator
from uuid import UUID

import pytest

from core.container import Container
from core.modules.auth import Principal
from core.modules.cleaning import PolarsCleaningEngine, default_steps
from core.modules.dataset import PolarsTabularFile
from core.modules.inference import JoblibModelPredictor
from core.modules.source import SampleDataConnector, SourceType
from core.modules.training import SklearnModelTrainer
from core.modules.user import Role
from core.testing import build_test_container
from worker.celery_app import celery_app
from worker.runtime import set_container_factory

ANALYST = Principal(UUID(int=7), "analyst@example.com", Role.ANALYST)


@pytest.fixture
def container() -> Iterator[Container]:
    """In-memory repos and storage with the real polars / sklearn adapters."""
    instance = build_test_container(
        tabular_file=PolarsTabularFile(),
        cleaning_engine=PolarsCleaningEngine(default_steps()),
        model_trainer=SklearnModelTrainer(),
        predictor=JoblibModelPredictor(),
        source_connectors={t: SampleDataConnector(t) for t in SourceType},
    )
    set_container_factory(lambda: instance)
    yield instance
    set_container_factory(None)


@pytest.fixture(autouse=True)
def eager() -> Iterator[None]:
    celery_app.conf.task_always_eager = True
    celery_app.conf.task_eager_propagates = True
    yield
    celery_app.conf.task_always_eager = False
