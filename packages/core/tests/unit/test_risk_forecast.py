import math
from datetime import UTC, datetime
from pathlib import Path

import numpy as np
import polars as pl
import pytest
from numpy.typing import NDArray

from core.modules.risk_model import (
    FORECAST_FEATURES,
    MAX_HORIZON,
    ExperimentSettings,
    FileExperimentWriter,
    HorizonOutOfRangeError,
    InvalidPeriodError,
    JoblibForecastModelStore,
    ParquetForecastData,
    ParquetForecastFeatures,
    PlattCalibrator,
    RiskForecastService,
    RiskForecastTrainingService,
    RiskModelExperimentService,
    UnknownDistrictError,
    forecast_candidates,
)
from core.modules.risk_model.domain.forecast import (
    STATIC_FEATURES,
    add_months,
    horizon_for,
    months_between,
    parse_period,
    risk_level,
)
from core.modules.risk_model.infrastructure.adapters import forecast_frame
from core.testing import FixedClock

NOW = datetime(2026, 12, 3, 10, 0, tzinfo=UTC)

# --- domain -----------------------------------------------------------------------------


def test_period_arithmetic() -> None:
    assert add_months("2025-12", 1) == "2026-01"
    assert add_months("2025-01", -1) == "2024-12"
    assert add_months("2025-11", 3) == "2026-02"
    assert months_between("2025-12", "2026-03") == 3
    assert months_between("2026-03", "2025-12") == -3
    assert parse_period("2026-02") == (2026, 2)


@pytest.mark.parametrize("bad", ["2026-13", "2026/02", "26-02", "febrero", ""])
def test_invalid_periods_are_rejected(bad: str) -> None:
    with pytest.raises(InvalidPeriodError):
        parse_period(bad)


def test_horizon_must_be_between_one_and_max() -> None:
    assert horizon_for("2025-12", "2026-01") == 1
    assert horizon_for("2025-12", "2026-06") == MAX_HORIZON
    with pytest.raises(HorizonOutOfRangeError, match="no es futuro"):
        horizon_for("2025-12", "2025-12")
    with pytest.raises(HorizonOutOfRangeError, match="raw:ingest"):
        horizon_for("2025-12", "2026-07")


def test_risk_levels() -> None:
    assert risk_level(0.40, alert_threshold=0.35, base_rate=0.17) == "alto"
    assert risk_level(0.35, alert_threshold=0.35, base_rate=0.17) == "alto"
    assert risk_level(0.20, alert_threshold=0.35, base_rate=0.17) == "medio"
    assert risk_level(0.05, alert_threshold=0.35, base_rate=0.17) == "bajo"
    with pytest.raises(ValueError):
        risk_level(math.nan, 0.3, 0.1)


# --- synthetic panel --------------------------------------------------------------------


def _panel(districts: int = 6, first_year: int = 2015) -> pl.DataFrame:
    rng = np.random.default_rng(7)
    rows = []
    for d in range(districts):
        risk = 0.15 + 0.1 * d
        for year in range(first_year, 2026):
            for month in range(1, 13):
                rain = float(rng.gamma(2.0, 20.0) * (2.0 if month in (1, 2, 3) else 0.5))
                wet = month in (1, 2, 3)
                y = int(rng.random() < (risk * 2.5 if wet else risk * 0.3))
                split = "train" if year <= 2019 else ("valid" if year <= 2022 else "test")
                row = {
                    "ubigeo": f"{d + 1:06d}",
                    "departamento": "DEP",
                    "provincia": "PROV",
                    "distrito": f"DISTRITO {d}",
                    "periodo": f"{year}-{month:02d}",
                    "split": split,
                    "emergencia_lluvias": y,
                    "mes": float(month),
                    "mes_sin": math.sin(2 * math.pi * (month - 1) / 12),
                    "mes_cos": math.cos(2 * math.pi * (month - 1) / 12),
                    "lluvia_mm": rain,
                    "lluvia_3m_mm": rain * 3,
                    "lluvia_anom_mm": rain - 30,
                    "lluvia_ratio_clim": rain / 31,
                    "lluvia_clim_mm": 30.0 + month + d,
                    "lluvia_anual_clim_mm": 400.0 + d,
                    "icen_lag2": round(year - 2020 + month / 100, 2),
                }
                row |= {f: float(d * 10 + i) for i, f in enumerate(STATIC_FEATURES)}
                row["region_costa"] = float(d % 2)
                row["region_sierra"] = float(1 - d % 2)
                row["region_selva_alta"] = 0.0
                row["region_selva_baja"] = 0.0
                rows.append(row)
    return pl.DataFrame(rows)


def _at(frame: pl.DataFrame, ubigeo: str, period: str, column: str) -> float | None:
    value = frame.filter((pl.col("ubigeo") == ubigeo) & (pl.col("periodo") == period))[column]
    return None if value.is_empty() else value.item()


@pytest.mark.parametrize("h", [1, 2, 3])
def test_forecast_features_only_use_data_known_h_months_before(h: int) -> None:
    panel = _panel()
    frame = forecast_frame(panel, h)
    u, t = "000002", "2020-06"
    before = add_months(t, -h)
    assert _at(frame, u, t, "ult_lluvia_mm") == _at(panel, u, before, "lluvia_mm")
    assert _at(frame, u, t, "ult_lluvia_3m_mm") == _at(panel, u, before, "lluvia_3m_mm")
    assert _at(frame, u, t, "ult_icen") == _at(panel, u, before, "icen_lag2")
    assert _at(frame, u, t, "ult_icen_previo") == _at(panel, u, add_months(before, -1), "icen_lag2")
    assert _at(frame, u, t, "ult_emergencia") == _at(panel, u, before, "emergencia_lluvias")
    district = panel.filter(pl.col("ubigeo") == u).sort("periodo")
    known = district.filter(pl.col("periodo") <= before)["emergencia_lluvias"]
    assert _at(frame, u, t, "emerg_prev_12m_conocido") == known.tail(12).sum()
    assert _at(frame, u, t, "emerg_hist_tasa_conocida") == pytest.approx(known.mean())
    same_month = district.filter((pl.col("mes") == 6.0) & (pl.col("periodo") < t))[
        "emergencia_lluvias"
    ]
    assert _at(frame, u, t, "emerg_mismo_mes_hist") == same_month.sum()


def test_changing_recent_months_does_not_change_the_forecast_features() -> None:
    h, u, t = 2, "000003", "2021-03"
    hidden = [add_months(t, -k) for k in range(h)]  # t and t-1: unknown when forecasting t
    panel = _panel()
    tampered = panel.with_columns(
        pl.when((pl.col("ubigeo") == u) & pl.col("periodo").is_in(hidden))
        .then(pl.lit(999.0))
        .otherwise(pl.col("lluvia_mm"))
        .alias("lluvia_mm"),
        pl.when((pl.col("ubigeo") == u) & pl.col("periodo").is_in(hidden))
        .then(1 - pl.col("emergencia_lluvias"))
        .otherwise(pl.col("emergencia_lluvias"))
        .alias("emergencia_lluvias"),
    )

    def features(p: pl.DataFrame) -> dict[str, float]:
        row = forecast_frame(p, h).filter((pl.col("ubigeo") == u) & (pl.col("periodo") == t))
        return row.select(FORECAST_FEATURES).to_dicts()[0]

    assert features(panel) == features(tampered)


def test_future_rows_are_built_from_the_last_known_data(tmp_path: Path) -> None:
    panel = _panel()
    path = tmp_path / "dataset.parquet"
    panel.write_parquet(path)
    features = ParquetForecastFeatures(path)
    assert features.last_period() == "2025-12"
    ids, x = features.rows("2026-02", 2, ["2", "000005"])
    assert [r["ubigeo"] for r in ids] == ["000002", "000005"]
    assert x.shape == (2, len(FORECAST_FEATURES))
    assert not np.isnan(x).any()
    row = dict(zip(FORECAST_FEATURES, x[0], strict=True))
    assert row["mes"] == 2.0
    assert row["lluvia_clim_mm"] == 30.0 + 2 + 1  # normal of February for district 1
    assert row["ult_lluvia_mm"] == _at(panel, "000002", "2025-12", "lluvia_mm")
    assert row["area_km2"] == _at(panel, "000002", "2025-12", "area_km2")
    with pytest.raises(UnknownDistrictError, match="999999"):
        features.rows("2026-02", 2, ["999999"])


def test_forecast_training_data_has_the_three_splits(tmp_path: Path) -> None:
    path = tmp_path / "dataset.parquet"
    _panel().write_parquet(path)
    data = ParquetForecastData(3).load(str(path))
    assert data.features == FORECAST_FEATURES
    assert data.train.rows == 6 * (5 * 12 - 4)  # first h + 1 months lack an ICEN history
    assert data.valid.rows == data.test.rows == 6 * 36
    assert set(data.test.years.tolist()) == {2023, 2024, 2025}


# --- calibration ------------------------------------------------------------------------


def test_platt_calibration_fixes_inflated_scores_and_keeps_the_order() -> None:
    rng = np.random.default_rng(0)
    true_p = rng.uniform(0.01, 0.6, 20_000)
    y = (rng.random(true_p.size) < true_p).astype(np.int64)
    inflated = np.sqrt(true_p)  # a weighted model: scores too high, same ranking
    calibration = PlattCalibrator().fit(inflated, y)
    p = calibration.transform(inflated)
    assert np.all(np.diff(p[np.argsort(inflated)]) >= 0)
    assert abs(p.mean() - y.mean()) < 0.01
    assert np.mean((p - y) ** 2) < np.mean((inflated - y) ** 2)


# --- services with fakes ----------------------------------------------------------------


class FakeFeatures:
    def __init__(self, last: str = "2025-12") -> None:
        self.last = last
        self.calls: list[tuple[str, int, list[str] | None]] = []

    def last_period(self) -> str:
        return self.last

    def rows(
        self, target_period: str, horizon: int, ubigeos: list[str] | None = None
    ) -> tuple[list[dict[str, str]], NDArray[np.float64]]:
        self.calls.append((target_period, horizon, ubigeos))
        ids = [
            {"ubigeo": u, "departamento": "D", "provincia": "P", "distrito": f"X{u}"}
            for u in (ubigeos or ["000001", "000002", "000003"])
        ]
        x = np.zeros((len(ids), len(FORECAST_FEATURES)))
        x[:, 0] = np.linspace(0.1, 0.9, len(ids))
        return ids, x


class FakeForecastModel:
    def __init__(self, horizon: int, features: tuple[str, ...] = FORECAST_FEATURES) -> None:
        self.horizon = horizon
        self.name = "fake"
        self.features = features
        self.alert_threshold = 0.5
        self.base_rate = 0.2
        self.data_until = "2025-12"

    def probability(self, x: NDArray[np.float64]) -> NDArray[np.float64]:
        return np.asarray(x[:, 0], dtype=np.float64)


class FakeStore:
    def __init__(self, features: tuple[str, ...] = FORECAST_FEATURES) -> None:
        self.loaded: list[int] = []
        self.saved: list[tuple[object, object, object]] = []
        self._features = features

    def load(self, horizon: int) -> FakeForecastModel:
        self.loaded.append(horizon)
        return FakeForecastModel(horizon, self._features)

    def save(self, summary: object, model: object, calibration: object) -> list[str]:
        self.saved.append((summary, model, calibration))
        return ["h.joblib"]


def test_forecast_service_uses_the_model_of_the_right_horizon() -> None:
    features, store = FakeFeatures(), FakeStore()
    service = RiskForecastService(features, store)
    out = service.predict("2026-02", ["000001", "000002", "000003"])
    assert store.loaded == [2]
    assert features.calls == [("2026-02", 2, ["000001", "000002", "000003"])]
    assert [f.ubigeo for f in out] == ["000003", "000002", "000001"]  # highest first
    assert [f.level for f in out] == ["alto", "alto", "bajo"]
    assert [f.alert for f in out] == [True, True, False]
    assert out[0].probability == pytest.approx(0.9)
    assert (out[0].horizon, out[0].data_until, out[0].target_period) == (2, "2025-12", "2026-02")


def test_forecast_service_rejects_months_out_of_range_and_stale_models() -> None:
    service = RiskForecastService(FakeFeatures(), FakeStore())
    with pytest.raises(HorizonOutOfRangeError):
        service.predict("2026-08", ["000001"])
    stale = RiskForecastService(FakeFeatures(), FakeStore(features=("otra",)))
    with pytest.raises(RuntimeError, match="otras variables"):
        stale.predict("2026-01", ["000001"])


# --- end to end on the synthetic panel --------------------------------------------------


class NoExplainer:
    def importances(self, model: object, x: object, features: object) -> list[object]:
        return []


def test_train_then_forecast_end_to_end(tmp_path: Path) -> None:
    path = tmp_path / "dataset.parquet"
    _panel().write_parquet(path)

    def experiment_for(horizon: int) -> RiskModelExperimentService:
        return RiskModelExperimentService(
            data=ParquetForecastData(horizon),
            candidates=[
                c
                for c in forecast_candidates(max_trials=1)
                if c.info.name in {"logistic_regression", "persistencia", "mismo_mes"}
            ],
            explainer=NoExplainer(),  # type: ignore[arg-type]
            writer=FileExperimentWriter(),
            clock=FixedClock(NOW),
            dataset_path=path,
            output_root=tmp_path / "experiments" / f"h{horizon}",
            settings=ExperimentSettings(shap_rows=0),
        )

    store = JoblibForecastModelStore(tmp_path / "models")
    features = ParquetForecastFeatures(path)
    trainer = RiskForecastTrainingService(
        experiment_for, features, PlattCalibrator(), store, FixedClock(NOW)
    )
    summary, paths = trainer.train(1)
    assert paths == [str(tmp_path / "models" / "h1.joblib"), str(tmp_path / "models" / "h1.json")]
    assert summary.horizon == 1
    assert summary.data_until == "2025-12"
    assert summary.calibration_years == (2023, 2024, 2025)
    assert summary.check_year == 2025
    assert summary.check.rows == 6 * 12
    assert 0 < summary.alert_threshold < 1
    assert summary.features == FORECAST_FEATURES
    assert (tmp_path / "experiments" / "h1" / "2026-12-03" / "results.csv").is_file()

    forecasts = RiskForecastService(features, store).predict("2026-01")
    assert len(forecasts) == 6
    assert all(0 < f.probability < 1 for f in forecasts)
    assert forecasts == sorted(forecasts, key=lambda f: -f.probability)
    assert {f.level for f in forecasts} <= {"bajo", "medio", "alto"}
    with pytest.raises(FileNotFoundError, match="model:train-forecast"):
        RiskForecastService(features, store).predict("2026-02")
