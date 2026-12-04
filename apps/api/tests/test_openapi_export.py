import json
from pathlib import Path

from api.openapi_export import main

REMOVED_ML_PREFIXES = (
    "/api/v1/datasets",
    "/api/v1/sources",
    "/api/v1/extractions",
    "/api/v1/cleaning",
    "/api/v1/training",
    "/api/v1/models",
    "/api/v1/inference",
    "/api/v1/jobs",
)


def test_export_writes_schema_without_touching_infrastructure(tmp_path: Path) -> None:
    out = tmp_path / "nested" / "openapi.json"
    assert main(["api.openapi_export", str(out)]) == 0
    schema = json.loads(out.read_text())
    paths = schema["paths"]
    for path in [
        "/health",
        "/api/v1/me",
        "/api/v1/evidence",
        "/api/v1/evidence/uploads",
        "/api/v1/evidence/photos",
        "/api/v1/evidence/documents",
        "/api/v1/evidence/summary",
        "/api/v1/evidence/{evidence_id}",
    ]:
        assert path in paths, path
    assert paths["/api/v1/evidence/documents"]["post"]["responses"]["202"]
    assert "DataResponse_EvidenceOut_" in schema["components"]["schemas"]
    for path in paths:
        assert not path.startswith(REMOVED_ML_PREFIXES), path
