import asyncio
import io

import polars as pl

from core.modules.dataset.application.ports import ParquetConversion, TablePreview
from core.modules.dataset.domain.errors import InvalidTabularFileError
from core.modules.dataset.domain.value_objects import ColumnSchema, SchemaSnapshot


class PolarsTabularFile:
    """``TabularFilePort`` backed by polars (CSV in, parquet out)."""

    async def csv_to_parquet(self, csv: bytes) -> ParquetConversion:
        return await asyncio.to_thread(self._csv_to_parquet, csv)

    async def preview(self, parquet: bytes, limit: int) -> TablePreview:
        return await asyncio.to_thread(self._preview, parquet, limit)

    @staticmethod
    def _csv_to_parquet(csv: bytes) -> ParquetConversion:
        try:
            frame = pl.read_csv(io.BytesIO(csv), try_parse_dates=True, infer_schema_length=10_000)
        except (pl.exceptions.PolarsError, UnicodeDecodeError) as exc:
            raise InvalidTabularFileError(f"Could not read the CSV file: {exc}") from exc
        if frame.width == 0:
            raise InvalidTabularFileError("The CSV file has no columns")
        schema = SchemaSnapshot(
            tuple(
                ColumnSchema(name, str(dtype), frame[name].null_count() > 0)
                for name, dtype in frame.schema.items()
            )
        )
        buffer = io.BytesIO()
        frame.write_parquet(buffer)
        return ParquetConversion(parquet=buffer.getvalue(), schema=schema, row_count=frame.height)

    @staticmethod
    def _preview(parquet: bytes, limit: int) -> TablePreview:
        try:
            frame = pl.read_parquet(io.BytesIO(parquet)).head(limit)
        except pl.exceptions.PolarsError as exc:
            raise InvalidTabularFileError(f"Could not read the parquet file: {exc}") from exc
        return TablePreview(columns=tuple(frame.columns), rows=frame.to_dicts())
