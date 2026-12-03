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
    for path in [
        "/api/v1/sources",
        "/api/v1/extractions",
        "/api/v1/cleaning/pipelines",
        "/api/v1/cleaning/runs",
        "/api/v1/training/jobs",
        "/api/v1/models",
        "/api/v1/models/{model_id}/versions/{version}/promote",
        "/api/v1/models/{model_id}/versions/{version}/archive",
        "/api/v1/inference/predict",
        "/api/v1/inference/batch",
    ]:
        assert path in schema["paths"], path
    assert schema["paths"]["/api/v1/extractions"]["post"]["responses"]["202"]
    assert "DataResponse_DatasetOut_" in schema["components"]["schemas"]
