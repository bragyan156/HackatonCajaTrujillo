"""Synthetic portfolio -> arrears rows -> trained model -> provision forecast, end to end.

The climate forecast is faked (no saved CatBoost models needed); everything else is real.
"""

import json
from datetime import UTC, datetime
from pathlib import Path

import numpy as np
import polars as pl
import pytest

from core.modules.credit_risk import (
    ARREARS_FEATURES,
    MAX_WINDOW,
    ArrearsModelNotFoundError,
    ArrearsTrainingService,
    CreditTerms,
    District,
    HistGradientBoostingArrearsTrainer,
    HorizonRule,
    InvalidWindowError,
    JoblibArrearsModelStore,
    LogisticArrearsTrainer,
    ParquetForecastWriter,
    PolarsArrearsData,
    PortfolioNotFoundError,
    PortfolioOutOfSyncError,
    PortfolioService,
    PortfolioSettings,
    ProvisionForecastService,
    SyntheticPortfolioGenerator,
    category_for,
    required_provision,
)
from core.modules.credit_risk.domain.sbs import credit_type, split_balance
from core.modules.credit_risk.infrastructure.adapters.arrears_data import climate_window
from core.modules.risk_model.domain.forecast import add_months
from core.testing import FixedClock

NOW = datetime(2026, 12, 4, 9, 0, tzinfo=UTC)
FIRST, LAST = "2017-01", "2021-12"
DISTRICTS = [
    ("130101", "LA LIBERTAD", "TRUJILLO", "TRUJILLO", 300_000),
    ("130102", "LA LIBERTAD", "TRUJILLO", "EL PORVENIR", 190_000),
    ("130201", "LA LIBERTAD", "ASCOPE", "ASCOPE", 7_000),
    ("130301", "LA LIBERTAD", "BOLIVAR", "BOLIVAR", 5_000),
    ("200101", "PIURA", "PIURA", "PIURA", 160_000),
    ("200104", "PIURA", "PIURA", "CASTILLA", 150_000),
    ("200201", "PIURA", "AYABACA", "AYABACA", 40_000),
    ("210101", "PUNO", "PUNO", "PUNO", 30_000),  # no clients there
]


def _periods(first: str, last: str) -> list[str]:
    out = [first]
    while out[-1] != last:
        out.append(add_months(out[-1], 1))
    return out


def _panel() -> pl.DataFrame:
    rng = np.random.default_rng(3)
    rows = []
    for k, (ubigeo, dep, prov, dist, pop) in enumerate(DISTRICTS):
        for period in _periods(FIRST, LAST):
            month = int(period[5:])
            rainy = month in (1, 2, 3, 4)
            el_nino = period[:4] == "2017" and month in (2, 3, 4)
            p = 0.05 + 0.25 * rainy + 0.6 * el_nino
            rows.append(
                {
                    "ubigeo": ubigeo,
                    "departamento": dep,
                    "provincia": prov,
                    "distrito": dist,
                    "periodo": period,
                    "emergencia_lluvias": int(rng.random() < p),
                    "lluvia_ratio_clim": float(1 + 2.5 * el_nino + rng.random()),
                    "poblacion": float(pop),
                    "latitud": -8.0 + k * 0.3,
                    "longitud": -79.0 + k * 0.2,
                }
            )
    return pl.DataFrame(rows)


class FakeClimate:
    """Forecast probability = 0.1 + 0.6 x (emergency that really happened in the target month)."""

    def __init__(self, panel: pl.DataFrame, last: str = LAST) -> None:
        self._panel = panel
        self._last = last

    def last_period(self) -> str:
        return self._last

    def rules(self, months: int) -> tuple[HorizonRule, ...]:
        return tuple(HorizonRule(h, 0.40, 0.17) for h in range(1, months + 1))

    def _prob(self, ubigeo: str, target: str, seen: dict[tuple[str, str], int]) -> float:
        return 0.1 + 0.6 * seen.get((ubigeo, target), 0)

    def _seen(self) -> dict[tuple[str, str], int]:
        return {
            (r["ubigeo"], r["periodo"]): int(r["emergencia_lluvias"])
            for r in self._panel.to_dicts()
        }

    def history(self, ubigeos: list[str], first_issue: str, max_horizon: int) -> pl.DataFrame:
        seen = self._seen()
        rows = [
            {
                "ubigeo": u,
                "periodo_emision": issue,
                "horizonte": h,
                "prob": self._prob(u, add_months(issue, h), seen),
            }
            for u in ubigeos
            for issue in _periods(first_issue, add_months(self._last, -1))
            for h in range(1, max_horizon + 1)
            if add_months(issue, h) <= self._last
        ]
        return pl.DataFrame(rows)

    def outlook(self, months: int) -> pl.DataFrame:
        rows = [
            {
                "ubigeo": d[0],
                "periodo_emision": self._last,
                "horizonte": h,
                "prob": 0.75 if d[0].startswith("2001") else 0.12,
            }
            for d in DISTRICTS
            for h in range(1, months + 1)
        ]
        return pl.DataFrame(rows)

    def observed(self, ubigeos: list[str], first: str) -> pl.DataFrame:
        return (
            self._panel.filter(pl.col("ubigeo").is_in(ubigeos))
            .sort("ubigeo", "periodo")
            .select(
                "ubigeo",
                "periodo",
                pl.col("emergencia_lluvias").cast(pl.Float64).alias("emergencia_zona"),
                pl.col("emergencia_lluvias")
                .cast(pl.Float64)
                .rolling_sum(6, min_samples=1)
                .over("ubigeo")
                .alias("emergencias_zona_6m"),
            )
            .filter(pl.col("periodo") >= first)
        )

    def districts(self) -> list[District]:
        return [
            District(u, dep, prov, dist, -8.0 + k * 0.3, -79.0 + k * 0.2)
            for k, (u, dep, prov, dist, _) in enumerate(DISTRICTS)
        ]


@pytest.fixture(scope="module")
def workspace(tmp_path_factory: pytest.TempPathFactory) -> dict[str, Path]:
    root = tmp_path_factory.mktemp("credit")
    climate = root / "clima.parquet"
    _panel().write_parquet(climate)
    service = PortfolioService(
        SyntheticPortfolioGenerator(climate), FixedClock(NOW), root / "cartera"
    )
    settings = PortfolioSettings(clients=150, first_period="2019-01", burn_in_months=6, seed=1)
    summary = service.generate(settings)
    return {"root": root, "climate": climate, "portfolio": Path(summary.output_dir)}


def _data(panel_path: Path, last: str = LAST) -> PolarsArrearsData:
    fake = FakeClimate(pl.read_parquet(panel_path), last)
    return PolarsArrearsData(fake, warmup_months=3, test_months=6)  # type: ignore[arg-type]


# --- generator ---------------------------------------------------------------------------


def test_portfolio_files_and_rules(workspace: dict[str, Path]) -> None:
    out = workspace["portfolio"]
    assert out.name == "2026-12-04"
    for name in ("clientes", "creditos", "snapshot_mensual", "asesores"):
        assert (out / f"{name}.parquet").is_file()
    assert (out / "README.md").is_file() and (out / "settings.json").is_file()
    clients = pl.read_parquet(out / "clientes.parquet")
    credits = pl.read_parquet(out / "creditos.parquet")
    snap = pl.read_parquet(out / "snapshot_mensual.parquet")
    advisors = pl.read_parquet(out / "asesores.parquet")

    assert clients.height == 150
    assert not [c for c in clients.columns if c.startswith("_")]  # hidden rules stay hidden
    assert set(clients["ubigeo_negocio"]) <= {d[0] for d in DISTRICTS}
    assert set(clients["asesor_id"]) <= set(advisors["asesor_id"])
    assert snap["periodo"].min() == "2019-01" and snap["periodo"].max() == LAST
    assert snap.select(pl.struct("credito_id", "periodo").is_unique().all()).item()
    assert set(snap["credito_id"]) == set(credits["credito_id"])

    parts = snap.select(
        pl.sum_horizontal(
            "sk_sin_garantia", "sk_gar_preferida", "sk_gar_muy_rapida", "sk_gar_autoliquidable"
        )
        - pl.col("saldo_capital")
    ).to_series()
    assert parts.abs().max() < 0.05  # rounding to cents
    assert (snap["dias_atraso"] >= 0).all()
    assert (snap["provision_constituida"] == snap["provision_requerida"]).all()

    # category and provision follow the SBS tables
    joined = snap.join(credits, on="credito_id").sample(300, seed=0)

    for r in joined.to_dicts():
        kind = credit_type(r["tipo_credito"])
        category = category_for(r["dias_atraso"], kind)
        assert r["categoria"] == category.label
        terms = CreditTerms(
            kind,
            split_balance(
                r["saldo_capital"],
                preferida=r["gar_preferida_monto"],
                muy_rapida_realizacion=r["gar_muy_rapida_monto"],
                autoliquidable=r["gar_autoliquidable_monto"],
            ),
            eligible_payroll=r["elegible_planilla"],
            pledge=r["pignoraticio"],
        )
        assert r["provision_requerida"] == pytest.approx(
            required_provision(category, terms), abs=0.05
        )


def test_generator_is_reproducible(workspace: dict[str, Path], tmp_path: Path) -> None:
    gen = SyntheticPortfolioGenerator(workspace["climate"])
    settings = PortfolioSettings(clients=150, first_period="2019-01", burn_in_months=6, seed=1)
    gen.generate(settings, str(tmp_path))
    again = pl.read_parquet(tmp_path / "snapshot_mensual.parquet")
    first = pl.read_parquet(workspace["portfolio"] / "snapshot_mensual.parquet")
    assert again.equals(first)


def test_generator_rejects_bad_settings(workspace: dict[str, Path], tmp_path: Path) -> None:
    gen = SyntheticPortfolioGenerator(workspace["climate"])
    with pytest.raises(ValueError):
        gen.generate(PortfolioSettings(clients=5), str(tmp_path))
    with pytest.raises(ValueError):
        gen.generate(PortfolioSettings(clients=50, first_period="2021-01"), str(tmp_path))


# --- training rows -------------------------------------------------------------------------


def test_training_rows_have_no_look_ahead(workspace: dict[str, Path]) -> None:
    data = _data(workspace["climate"]).training_data(str(workspace["portfolio"]))
    assert data.features == ARREARS_FEATURES
    assert data.train.x.shape == (data.train.rows, len(ARREARS_FEATURES))
    assert (data.test_from, data.train_until, data.data_until) == ("2021-07", "2021-06", LAST)
    # train targets end before the first test issue month
    train_targets = {
        add_months(p, int(h))
        for p, h in zip(data.train.issue_period, data.train.horizon, strict=True)
    }
    assert max(train_targets) <= data.train_until
    assert min(data.test.issue_period) >= data.test_from
    assert set(np.unique(data.train.horizon)) == set(range(1, MAX_WINDOW + 1))
    assert data.train.y.min() >= 0 and data.train.y.max() <= 6
    assert np.allclose(
        data.test.realized_provision,
        data.test.provision_by_bucket[np.arange(data.test.rows), data.test.y],
    )
    # the climate of the window is in the rows
    col = ARREARS_FEATURES.index("clima_prob_alguna_ventana")
    assert np.nanmax(data.train.x[:, col]) <= 1.0


def test_climate_window_features() -> None:
    probs = np.array([[0.1, 0.5, 0.2], [0.8, np.nan, 0.1]])
    rules = tuple(HorizonRule(h, 0.4, 0.17) for h in (1, 2, 3))
    out = climate_window(probs, np.array([2, 1]), rules)
    assert out["clima_prob_mes"].tolist() == pytest.approx([0.5, 0.8])
    assert out["clima_prob_max_ventana"].tolist() == pytest.approx([0.5, 0.8])
    assert out["clima_prob_alguna_ventana"][0] == pytest.approx(1 - 0.9 * 0.5)
    assert out["clima_meses_alerta_ventana"].tolist() == [1.0, 1.0]
    missing = climate_window(probs, np.array([3, 3]), rules)  # row 2 has a gap in month 2
    assert np.isnan(missing["clima_prob_mes"][1]) and np.isnan(missing["clima_prob_max_ventana"][1])


def test_out_of_sync_and_missing_portfolio(workspace: dict[str, Path], tmp_path: Path) -> None:
    with pytest.raises(PortfolioOutOfSyncError):
        _data(workspace["climate"], last="2022-01").training_data(str(workspace["portfolio"]))
    with pytest.raises(PortfolioNotFoundError):
        _data(workspace["climate"]).training_data(str(tmp_path))


# --- train, then forecast --------------------------------------------------------------------


def test_train_then_forecast_every_window(workspace: dict[str, Path]) -> None:
    root = workspace["root"]
    data = _data(workspace["climate"])
    store = JoblibArrearsModelStore(root / "modelos")
    with pytest.raises(ArrearsModelNotFoundError):
        store.load()
    trainers = [
        HistGradientBoostingArrearsTrainer(max_iter=25, min_samples_leaf=20),
        LogisticArrearsTrainer(max_iter=60),
    ]
    service = ArrearsTrainingService(data, trainers, store, FixedClock(NOW), valid_months=6)
    summary, paths = service.train(str(workspace["portfolio"]))
    assert [Path(p).name for p in paths] == ["arrears_model.joblib", "arrears_model.json"]
    report = json.loads(Path(paths[1]).read_text(encoding="utf-8"))
    # every candidate is scored on the validation months; the lowest log loss wins
    assert [c.name for c in summary.candidates] == ["hist_gradient_boosting", "regresion_logistica"]
    best = min(summary.candidates, key=lambda c: c.valid.log_loss)
    assert summary.model_name == best.name == report["model_name"]
    assert summary.valid_from == add_months(summary.test_from, -6)
    assert summary.valid_rows > 0 and all(
        c.valid.rows == summary.valid_rows for c in summary.candidates
    )
    assert summary.baseline_valid is not None
    assert [c["name"] for c in report["candidates"]] == [c.name for c in summary.candidates]
    assert report["training"]["iterations"] >= 1
    assert set(summary.feature_importances) == set(ARREARS_FEATURES)
    assert set(summary.by_horizon_baseline) == set(summary.by_horizon)
    assert 0 <= summary.model.bucket_accuracy <= 1
    assert summary.model.log_loss < 2.5
    assert {g.group for g in summary.importances} >= {"clima pronosticado", "rubro y actividad"}
    assert set(summary.by_horizon) <= set(range(1, MAX_WINDOW + 1))
    assert summary.rubro_effect  # one entry per activity seen in test

    model = store.load()
    proba = model.predict_proba(data.training_data(str(workspace["portfolio"])).test.x[:50])
    assert proba.shape == (50, 7) and np.allclose(proba.sum(axis=1), 1.0)

    service = ProvisionForecastService(
        data, store, ParquetForecastWriter(), FixedClock(NOW), root / "predicciones"
    )
    with pytest.raises(InvalidWindowError):
        service.forecast(str(workspace["portfolio"]), 7)
    run = service.forecast(str(workspace["portfolio"]), MAX_WINDOW)
    assert run.output_dir.endswith(LAST)
    assert run.max_months == MAX_WINDOW
    assert len(run.zones) == len(DISTRICTS) * MAX_WINDOW  # every district on the map
    assert len(run.zone_months) == len(DISTRICTS) * MAX_WINDOW
    piura = next(z for z in run.zones if z.ubigeo == "200101" and z.meses == 1)
    assert piura.estado == "critico" and piura.periodo_desde == "2022-01"
    assert next(z for z in run.zones if z.ubigeo == "210101").creditos == 0

    active = pl.read_parquet(workspace["portfolio"] / "snapshot_mensual.parquet").filter(
        pl.col("periodo") == LAST
    )
    for months in range(1, MAX_WINDOW + 1):
        total = run.totals_for(months)
        credits = [c for c in run.credits if c.meses == months]
        assert total.creditos == len(credits) == active.height
        assert total.periodo_hasta == add_months(LAST, months)
        assert total.provision_constituida == pytest.approx(
            active["provision_constituida"].sum(), rel=1e-6
        )
        assert total.gasto_provisiones_esperado == pytest.approx(
            sum(c.gasto_provisiones_esperado for c in credits), rel=1e-6, abs=1e-6
        )
        assert sum(total.zonas_por_estado.values()) == len(DISTRICTS)
        assert sum(total.gasto_por_estado.values()) == pytest.approx(
            total.gasto_provisiones_esperado, rel=1e-6, abs=1e-6
        )

    out = Path(run.output_dir)
    zones = pl.read_parquet(out / "pronostico_zona.parquet")
    credits_table = pl.read_parquet(out / "pronostico_credito.parquet")
    assert zones.height == len(DISTRICTS) * MAX_WINDOW
    assert credits_table.height == active.height * MAX_WINDOW
    assert "prob_tramo_31-60" in credits_table.columns
    probs = credits_table.select(pl.sum_horizontal(pl.col("^prob_tramo_.*$"))).to_series()
    assert (probs - 1.0).abs().max() < 1e-6
    summary_json = json.loads((out / "resumen.json").read_text(encoding="utf-8"))
    assert summary_json["data_until"] == LAST and len(summary_json["windows"]) == MAX_WINDOW
