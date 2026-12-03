import asyncio
import io
from collections.abc import Mapping, Sequence
from typing import Any

import pandera.polars as pa
import polars as pl

from core.modules.cleaning.application.ports import CleaningOutcome, CleaningStepPort
from core.modules.cleaning.domain.entities import CleaningStep, QualityReport, StepType
from core.modules.cleaning.domain.errors import InvalidCleaningStepError
from core.modules.dataset.domain.value_objects import ColumnSchema, SchemaSnapshot
from core.shared.domain.errors import ValidationError


class PolarsCleaningEngine:
    """Applies ordered steps with polars, then checks a pandera data contract.

    The contract is derived from the pipeline: columns touched by a ``null_strategy`` step must
    have no nulls, ``dedupe`` makes whole rows unique, and ``minmax``-normalized columns stay in
    [0, 1]. Violations are written to the quality report; they do not abort the run.
    """

    def __init__(self, steps: Mapping[StepType, CleaningStepPort]) -> None:
        self._steps = steps

    async def run(self, parquet: bytes, steps: Sequence[CleaningStep]) -> CleaningOutcome:
        return await asyncio.to_thread(self._run, parquet, steps)

    def _run(self, parquet: bytes, steps: Sequence[CleaningStep]) -> CleaningOutcome:
        try:
            frame = pl.read_parquet(io.BytesIO(parquet))
        except pl.exceptions.PolarsError as exc:
            raise ValidationError(f"Could not read the input version: {exc}") from exc
        rows_before = frame.height
        for step in steps:
            adapter = self._steps.get(step.type)
            if adapter is None:
                raise InvalidCleaningStepError(f"No adapter for step {step.type.value!r}")
            try:
                frame = adapter.apply(frame, step.params)
            except pl.exceptions.PolarsError as exc:
                raise InvalidCleaningStepError(f"Step {step.type.value} failed: {exc}") from exc

        report = QualityReport(
            passed=not (violations := self._check_contract(frame, steps)),
            rows_before=rows_before,
            rows_after=frame.height,
            null_counts={c: frame[c].null_count() for c in frame.columns},
            violations=tuple(violations),
        )
        buffer = io.BytesIO()
        frame.write_parquet(buffer)
        schema = SchemaSnapshot(
            tuple(
                ColumnSchema(n, str(t), frame[n].null_count() > 0) for n, t in frame.schema.items()
            )
        )
        return CleaningOutcome(buffer.getvalue(), schema, frame.height, report)

    @staticmethod
    def _check_contract(frame: pl.DataFrame, steps: Sequence[CleaningStep]) -> list[str]:
        non_null: set[str] = set()
        bounded: set[str] = set()
        unique = False
        for step in steps:
            cols = step.params.get("columns")
            if step.type is StepType.NULL_STRATEGY:
                non_null |= set(cols) if isinstance(cols, list) else set(frame.columns)
            elif step.type is StepType.DEDUPE:
                unique = not step.params.get("subset")
            elif (
                step.type is StepType.NORMALIZE and step.params.get("method", "minmax") == "minmax"
            ):
                bounded |= (
                    set(cols)
                    if isinstance(cols, list)
                    else {c for c, t in frame.schema.items() if t.is_numeric()}
                )
        columns: dict[str, Any] = {}
        for name in frame.columns:
            checks = [pa.Check.in_range(0, 1)] if name in bounded else []
            columns[name] = pa.Column(
                frame.schema[name], checks=checks, nullable=name not in non_null, required=True
            )
        schema = pa.DataFrameSchema(columns, unique=list(frame.columns) if unique else None)
        try:
            schema.validate(frame, lazy=True)
        except pa.errors.SchemaErrors as exc:
            return sorted({_describe(row) for row in exc.failure_cases.iter_rows(named=True)})
        return []


def _describe(row: Mapping[str, Any]) -> str:
    return f"{row.get('column') or 'dataframe'}: {row.get('check')}"
