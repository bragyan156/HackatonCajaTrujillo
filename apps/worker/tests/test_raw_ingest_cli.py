from pathlib import Path

import pytest

from core.modules.raw_ingestion import DEFAULT_CATALOG
from worker.raw_ingest import main


def test_list_prints_the_catalog_without_downloading(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    assert main(["--root", str(tmp_path), "--list"]) == 0
    out = capsys.readouterr().out
    for spec in DEFAULT_CATALOG:
        assert spec.key in out
    assert not (tmp_path / "manifest.csv").exists()


def test_unknown_source_is_an_error(tmp_path: Path) -> None:
    with pytest.raises(Exception, match="nope"):
        main(["--root", str(tmp_path), "--only", "nope"])
