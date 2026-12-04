from pathlib import Path

import pytest

from worker.run_risk_experiments import latest_dataset, parse_args


def test_latest_dataset_is_the_newest_dated_folder(tmp_path: Path) -> None:
    for day in ("2026-11-30", "2026-12-03", "2026-12-01"):
        (tmp_path / day).mkdir()
        (tmp_path / day / "dataset.parquet").write_bytes(b"")
    assert latest_dataset(tmp_path) == tmp_path / "2026-12-03" / "dataset.parquet"


def test_latest_dataset_explains_how_to_build_one(tmp_path: Path) -> None:
    with pytest.raises(FileNotFoundError, match="dataset:build"):
        latest_dataset(tmp_path)


def test_args_have_the_protocol_defaults() -> None:
    args = parse_args([])
    assert args.trials == 20
    assert args.maxent_rows == 50_000
    assert args.shap_rows == 2000
    assert args.out == Path("data/experiments")
    assert args.only is None


def test_only_accepts_known_models_and_trials_must_be_positive() -> None:
    assert parse_args(["--only", "xgboost", "persistencia"]).only == ["xgboost", "persistencia"]
    with pytest.raises(SystemExit):
        parse_args(["--only", "nope"])
    with pytest.raises(SystemExit):
        parse_args(["--trials", "0"])
