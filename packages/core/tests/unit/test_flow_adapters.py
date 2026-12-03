import io
from typing import Any
from uuid import UUID

import polars as pl
import pytest
from cryptography.fernet import Fernet

from core.config import Settings
from core.modules.cleaning import PolarsCleaningEngine, default_steps
from core.modules.cleaning.domain.entities import CleaningStep, StepType
from core.modules.cleaning.domain.errors import InvalidCleaningStepError
from core.modules.inference import JoblibModelPredictor
from core.modules.inference.domain.errors import InvalidPredictionInputError
from core.modules.source import FernetSecretCipher, FileCsvConnector
from core.modules.training import Algorithm, SklearnModelTrainer
from core.modules.training.domain.errors import InvalidTrainingRequestError
from core.shared.domain.errors import ValidationError
from core.shared.infrastructure.queue.celery_queue import CeleryJobQueue
from core.shared.infrastructure.queue.task_names import TASK_NAMES
from core.testing import InMemoryObjectStorage


def parquet(**columns: list[Any]) -> bytes:
    buffer = io.BytesIO()
    pl.DataFrame(columns).write_parquet(buffer)
    return buffer.getvalue()


def read(data: bytes) -> pl.DataFrame:
    return pl.read_parquet(io.BytesIO(data))


async def run_steps(data: bytes, *steps: CleaningStep) -> Any:
    return await PolarsCleaningEngine(default_steps()).run(data, steps)


async def test_dedupe_null_strategy_and_contract_pass() -> None:
    data = parquet(a=[1, 1, 2, None], b=["x", "x", "y", "z"])
    outcome = await run_steps(
        data,
        CleaningStep(StepType.DEDUPE),
        CleaningStep(StepType.NULL_STRATEGY, {"strategy": "drop"}),
    )
    assert outcome.row_count == 2 and read(outcome.parquet)["a"].to_list() == [1, 2]
    assert outcome.report.passed and outcome.report.rows_before == 4
    assert outcome.report.rows_after == 2


async def test_contract_violation_is_reported_not_raised() -> None:
    fixed = await run_steps(
        parquet(a=[1, None]),
        CleaningStep(StepType.NULL_STRATEGY, {"strategy": "mean", "columns": ["a"]}),
    )
    assert fixed.report.passed
    # 'zero' only fills numeric columns, so the string column keeps its null.
    unfixed = await run_steps(
        parquet(a=["x", None]),
        CleaningStep(StepType.NULL_STRATEGY, {"strategy": "zero", "columns": ["a"]}),
    )
    assert not unfixed.report.passed and unfixed.report.violations
    assert unfixed.row_count == 2


async def test_cast_outlier_and_normalize() -> None:
    data = parquet(v=[1, 2, 3, 4, 100], s=["1", "2", "3", "4", "5"])
    outcome = await run_steps(
        data,
        CleaningStep(StepType.CAST, {"columns": {"s": "int"}}),
        CleaningStep(StepType.OUTLIER, {"columns": ["v"], "method": "iqr", "action": "drop"}),
        CleaningStep(StepType.NORMALIZE, {"columns": ["v"], "method": "minmax"}),
    )
    frame = read(outcome.parquet)
    assert frame.schema["s"] == pl.Int64 and frame.height == 4
    assert frame["v"].min() == 0.0 and frame["v"].max() == 1.0 and outcome.report.passed


async def test_bad_step_parameters_are_validation_errors() -> None:
    with pytest.raises(InvalidCleaningStepError):
        await run_steps(parquet(a=[1]), CleaningStep(StepType.CAST, {"columns": {"zzz": "int"}}))
    with pytest.raises(InvalidCleaningStepError):
        await run_steps(parquet(a=[1]), CleaningStep(StepType.NULL_STRATEGY, {"strategy": "nope"}))


async def test_trainer_and_predictor_round_trip() -> None:
    xs = list(range(20))
    data = parquet(x=xs, y=[float(v) * 2 + 1 for v in xs], label=[v % 2 for v in xs])
    reg = await SklearnModelTrainer().train(data, "y", Algorithm.LINEAR_REGRESSION, {})
    assert reg.metrics["r2"] > 0.99
    predictor = JoblibModelPredictor()
    model = predictor.load(reg.artifact)
    assert predictor.predict(model, [{"x": 10, "label": 0}])[0] == pytest.approx(21.0, abs=1e-6)

    clf = await SklearnModelTrainer().train(
        data, "label", Algorithm.RANDOM_FOREST, {"n_estimators": 5}
    )
    assert 0.0 <= clf.metrics["accuracy"] <= 1.0
    table = predictor.predict_parquet(predictor.load(clf.artifact), data)
    assert table.row_count == 20 and "prediction" in read(table.parquet).columns

    log = await SklearnModelTrainer().train(data, "label", Algorithm.LOGISTIC_REGRESSION, {})
    assert "f1_macro" in log.metrics


async def test_trainer_and_predictor_reject_bad_input() -> None:
    data = parquet(x=[1, 2, 3, 4, 5, 6], t=[0, 1, 0, 1, 0, 1], s=["a"] * 6)
    with pytest.raises(InvalidTrainingRequestError):
        await SklearnModelTrainer().train(data, "t", Algorithm.RANDOM_FOREST, {"bogus": 1})
    with pytest.raises(InvalidTrainingRequestError):
        await SklearnModelTrainer().train(
            parquet(s=["a"] * 6, t=[1] * 6), "t", Algorithm.RANDOM_FOREST, {}
        )
    with pytest.raises(InvalidTrainingRequestError):
        await SklearnModelTrainer().train(parquet(x=[1], t=[1]), "t", Algorithm.RANDOM_FOREST, {})
    model = JoblibModelPredictor().load(
        (await SklearnModelTrainer().train(data, "t", Algorithm.RANDOM_FOREST, {})).artifact
    )
    with pytest.raises(InvalidPredictionInputError):
        JoblibModelPredictor().predict(model, [{"other": 1}])


def test_fernet_cipher_round_trip_and_missing_key() -> None:
    cipher = FernetSecretCipher(Fernet.generate_key().decode())
    token = cipher.encrypt({"password": "p4ss"})
    assert "p4ss" not in token and cipher.decrypt(token) == {"password": "p4ss"}
    with pytest.raises(ValidationError):
        FernetSecretCipher(None).encrypt({"a": 1})


async def test_file_connector_reads_csv_from_the_bucket_only() -> None:
    storage = InMemoryObjectStorage()
    await storage.upload("raw/a/uploads/x.csv", b"a\n1\n")
    connector = FileCsvConnector(storage)
    assert await connector.fetch_csv({"path": "raw/a/uploads/x.csv"}, {}) == b"a\n1\n"
    for bad in [{}, {"path": "raw/../x.csv"}, {"path": "raw/a.parquet"}]:
        with pytest.raises(ValidationError):
            await connector.fetch_csv(bad, {})


async def test_celery_queue_sends_tasks_by_name() -> None:
    sent: list[tuple[str, dict[str, Any]]] = []

    class FakeApp:
        def send_task(self, name: str, kwargs: dict[str, Any]) -> None:
            sent.append((name, kwargs))

    queue = CeleryJobQueue(Settings(), app=FakeApp())  # type: ignore[arg-type]
    await queue.enqueue("training", UUID(int=1), {"k": 1})
    assert sent == [(TASK_NAMES["training"], {"job_id": str(UUID(int=1)), "payload": {"k": 1}})]
    with pytest.raises(ValueError):
        await queue.enqueue("unknown", UUID(int=1), {})
