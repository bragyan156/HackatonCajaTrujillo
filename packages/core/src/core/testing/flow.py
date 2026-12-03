"""In-memory fakes for the extraction -> cleaning -> training -> inference flow ports."""

import json
from collections.abc import Mapping, Sequence
from typing import Any
from uuid import UUID

from core.modules.cleaning.application.ports import CleaningOutcome
from core.modules.cleaning.domain.entities import (
    CleaningPipeline,
    CleaningRun,
    CleaningStep,
    QualityReport,
    StepType,
)
from core.modules.dataset.domain.value_objects import ColumnSchema, SchemaSnapshot
from core.modules.extraction.domain.entities import ExtractionRun
from core.modules.inference.application.ports import PredictedTable
from core.modules.inference.domain.entities import PredictionBatch
from core.modules.model_registry.domain.entities import Model, ModelVersion
from core.modules.source.domain.entities import Source, SourceType
from core.modules.source.domain.errors import DuplicateSourceError
from core.modules.training.application.ports import TrainedModel
from core.modules.training.domain.entities import Algorithm, TrainingJob
from core.shared.domain.errors import ConflictError, NotFoundError

SAMPLE_CSV = b"id,score,label\n1,0.5,a\n1,0.5,a\n2,,b\n3,2.5,a\n4,3.5,b\n"


class _Store[T]:
    def __init__(self) -> None:
        self.items: dict[UUID, T] = {}


class InMemorySourceRepository(_Store[Source]):
    async def add(self, source: Source) -> Source:
        if any(s.name == source.name for s in self.items.values()):
            raise DuplicateSourceError(source.name)
        self.items[source.id] = source
        return source

    async def get(self, source_id: UUID) -> Source | None:
        return self.items.get(source_id)

    async def get_by_name(self, name: str) -> Source | None:
        return next((s for s in self.items.values() if s.name == name), None)

    async def list(self) -> list[Source]:
        return sorted(self.items.values(), key=lambda s: s.created_at, reverse=True)


class FakeCipher:
    """Reversible but obviously not plaintext, so tests can assert nothing leaks."""

    def encrypt(self, secret: Mapping[str, Any]) -> str:
        return "enc:" + json.dumps(dict(secret))[::-1]

    def decrypt(self, token: str) -> dict[str, Any]:
        loaded: dict[str, Any] = json.loads(token.removeprefix("enc:")[::-1])
        return loaded


class FakeConnector:
    """Returns fixed CSV bytes and records the credentials it received."""

    def __init__(self, source_type: SourceType, csv: bytes = SAMPLE_CSV) -> None:
        self.source_type = source_type
        self.csv = csv
        self.received: list[tuple[Mapping[str, Any], Mapping[str, Any]]] = []

    async def fetch_csv(self, config: Mapping[str, Any], credentials: Mapping[str, Any]) -> bytes:
        self.received.append((config, credentials))
        return self.csv


class _RunRepository[T]:
    """update/get/list/get_by_job_id over entities that carry ``id`` and ``job_id``."""

    def __init__(self) -> None:
        self.items: dict[UUID, Any] = {}

    async def add(self, item: Any) -> Any:
        self.items[item.id] = item
        return item

    async def get(self, item_id: UUID) -> Any | None:
        return self.items.get(item_id)

    async def get_by_job_id(self, job_id: UUID) -> Any | None:
        return next((i for i in self.items.values() if i.job_id == job_id), None)

    async def update(self, item: Any) -> Any:
        self.items[item.id] = item
        return item

    async def list(self) -> list[Any]:
        return sorted(self.items.values(), key=lambda i: i.created_at, reverse=True)


class InMemoryExtractionRunRepository(_RunRepository[ExtractionRun]):
    pass


class InMemoryCleaningRunRepository(_RunRepository[CleaningRun]):
    pass


class InMemoryTrainingJobRepository(_RunRepository[TrainingJob]):
    pass


class InMemoryPredictionBatchRepository(_RunRepository[PredictionBatch]):
    pass


class InMemoryPipelineRepository:
    def __init__(self) -> None:
        self.items: dict[UUID, CleaningPipeline] = {}

    async def add(self, pipeline: CleaningPipeline) -> CleaningPipeline:
        self.items[pipeline.id] = pipeline
        return pipeline

    async def get(self, pipeline_id: UUID) -> CleaningPipeline | None:
        return self.items.get(pipeline_id)

    async def get_by_name(self, dataset_id: UUID, name: str) -> CleaningPipeline | None:
        return next(
            (p for p in self.items.values() if p.dataset_id == dataset_id and p.name == name), None
        )

    async def list(self, dataset_id: UUID | None = None) -> list[CleaningPipeline]:
        return [p for p in self.items.values() if dataset_id in (None, p.dataset_id)]


class FakeCleaningEngine:
    """Drops exact duplicate lines of the fake 'parquet' (JSON) payload for ``dedupe`` steps."""

    async def run(self, parquet: bytes, steps: Sequence[CleaningStep]) -> CleaningOutcome:
        data = json.loads(parquet)
        rows = data["rows"]
        if any(s.type is StepType.DEDUPE for s in steps):
            unique = [dict(t) for t in {tuple(sorted(r.items())) for r in rows}]
            rows = sorted(unique, key=lambda r: json.dumps(r, sort_keys=True))
        payload = json.dumps({"columns": data["columns"], "rows": rows}).encode()
        report = QualityReport(True, len(data["rows"]), len(rows), {}, ())
        schema = SchemaSnapshot(tuple(ColumnSchema(c, "String", False) for c in data["columns"]))
        return CleaningOutcome(payload, schema, len(rows), report)


class InMemoryModelRegistry:
    def __init__(self) -> None:
        self.models: dict[UUID, Model] = {}
        self.versions: dict[UUID, ModelVersion] = {}

    async def add_model(self, model: Model) -> Model:
        self.models[model.id] = model
        return model

    async def get_model(self, model_id: UUID) -> Model | None:
        return self.models.get(model_id)

    async def get_model_by_name(self, name: str) -> Model | None:
        return next((m for m in self.models.values() if m.name == name), None)

    async def list_models(self) -> list[Model]:
        return sorted(self.models.values(), key=lambda m: m.created_at, reverse=True)

    async def add_version(self, version: ModelVersion) -> ModelVersion:
        if any(
            v.model_id == version.model_id and v.version == version.version
            for v in self.versions.values()
        ):
            raise ConflictError("Version already exists")
        self.versions[version.id] = version
        return version

    async def get_version(self, model_id: UUID, version: int) -> ModelVersion | None:
        return next(
            (v for v in self.versions.values() if v.model_id == model_id and v.version == version),
            None,
        )

    async def get_version_by_id(self, version_id: UUID) -> ModelVersion | None:
        return self.versions.get(version_id)

    async def list_versions(self, model_id: UUID) -> list[ModelVersion]:
        found = [v for v in self.versions.values() if v.model_id == model_id]
        return sorted(found, key=lambda v: v.version, reverse=True)

    async def next_version_number(self, model_id: UUID) -> int:
        return (
            max((v.version for v in self.versions.values() if v.model_id == model_id), default=0)
            + 1
        )

    async def update_versions(self, versions: Sequence[ModelVersion]) -> None:
        for v in versions:
            self.versions[v.id] = v


class InMemoryModelArtifactStorage:
    def __init__(self) -> None:
        self.objects: dict[str, bytes] = {}

    async def save(self, model_id: UUID, version: int, artifact: bytes) -> str:
        path = f"models/{model_id}/{version}/model.joblib"
        self.objects[path] = artifact
        return path

    async def load(self, path: str) -> bytes:
        if path not in self.objects:
            raise NotFoundError(f"Artifact {path} not found")
        return self.objects[path]


class FakeModelTrainer:
    """'Trains' by storing the target column name. Predictions are constant."""

    def __init__(self) -> None:
        self.calls: list[tuple[str, Algorithm, Mapping[str, Any]]] = []

    async def train(
        self,
        parquet: bytes,
        target_column: str,
        algorithm: Algorithm,
        hyperparameters: Mapping[str, Any],
    ) -> TrainedModel:
        self.calls.append((target_column, algorithm, hyperparameters))
        return TrainedModel(artifact=f"model:{target_column}".encode(), metrics={"accuracy": 1.0})


class FakePredictor:
    """Loads the fake artifact and predicts ``len(row)`` for every row."""

    def __init__(self) -> None:
        self.loads = 0

    def load(self, artifact: bytes) -> Any:
        self.loads += 1
        return artifact.decode()

    def predict(self, model: Any, rows: Sequence[Mapping[str, Any]]) -> list[Any]:
        return [len(r) for r in rows]

    def predict_parquet(self, model: Any, parquet: bytes) -> PredictedTable:
        data = json.loads(parquet)
        rows = [{**r, "prediction": len(r)} for r in data["rows"]]
        payload = json.dumps({"columns": [*data["columns"], "prediction"], "rows": rows})
        return PredictedTable(payload.encode(), len(rows))
