import pytest

from core.modules.dataset.domain.errors import InvalidTabularFileError
from core.modules.dataset.infrastructure.adapters.polars_tabular import PolarsTabularFile


async def test_csv_round_trips_through_parquet_with_schema_and_preview() -> None:
    adapter = PolarsTabularFile()
    conversion = await adapter.csv_to_parquet(b"id,score,label\n1,0.5,a\n2,,b\n3,1.5,\n")
    assert conversion.row_count == 3
    by_name = {c.name: c for c in conversion.schema.columns}
    assert by_name["id"].dtype == "Int64" and not by_name["id"].nullable
    assert by_name["score"].dtype == "Float64" and by_name["score"].nullable

    preview = await adapter.preview(conversion.parquet, 2)
    assert preview.columns == ("id", "score", "label")
    assert len(preview.rows) == 2 and preview.rows[0]["id"] == 1


async def test_unreadable_csv_is_a_validation_error() -> None:
    with pytest.raises(InvalidTabularFileError):
        await PolarsTabularFile().csv_to_parquet(b"")
