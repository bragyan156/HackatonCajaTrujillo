import json
from pathlib import Path

from api.openapi_export import main


def test_export_writes_schema_without_touching_infrastructure(tmp_path: Path) -> None:
    out = tmp_path / "nested" / "openapi.json"
    assert main(["api.openapi_export", str(out)]) == 0
    schema = json.loads(out.read_text())
    assert "/api/v1/datasets" in schema["paths"]
    assert "/api/v1/datasets/{dataset_id}/versions" in schema["paths"]
    assert "/health" in schema["paths"]
    assert "DataResponse_DatasetOut_" in schema["components"]["schemas"]
