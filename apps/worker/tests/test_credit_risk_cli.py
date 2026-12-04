from pathlib import Path

import pytest

from core.modules.credit_risk import (
    ArrearsMetrics,
    ArrearsTrainingSummary,
    CreditForecast,
    GroupImportance,
    PortfolioSummary,
    ProvisionForecastRun,
    WindowTotals,
    ZoneForecast,
)
from worker.forecast_provisions import parse_args as forecast_args
from worker.forecast_provisions import render as render_forecast
from worker.generate_portfolio import parse_args as generate_args
from worker.generate_portfolio import render as render_portfolio
from worker.train_arrears import latest_portfolio
from worker.train_arrears import parse_args as train_args
from worker.train_arrears import render as render_training


def test_generate_defaults_and_validation() -> None:
    args = generate_args([])
    assert (args.clientes, args.desde, args.semilla) == (3000, "2021-01", 42)
    assert args.salida == Path("data/synthetic/cartera")
    with pytest.raises(SystemExit):
        generate_args(["--clientes", "3"])


def test_forecast_window_must_be_one_to_six() -> None:
    args = forecast_args(["--meses", "4", "--estado", "critico", "alto"])
    assert (args.meses, args.estado, args.top) == (4, ["critico", "alto"], 10)
    assert args.salida == Path("data/predictions/provisiones")
    for bad in (["--meses", "0"], ["--meses", "7"], ["--estado", "rojo"], ["--top", "0"]):
        with pytest.raises(SystemExit):
            forecast_args(bad)


def test_train_defaults_and_latest_portfolio(tmp_path: Path) -> None:
    args = train_args([])
    assert args.modelos == Path("data/models/arrears")
    assert args.modelos_clima == Path("data/models/risk_forecast")
    with pytest.raises(SystemExit):
        latest_portfolio(tmp_path)
    for day in ("2026-12-01", "2026-12-04", "2026-12-02"):
        (tmp_path / day).mkdir()
        (tmp_path / day / "snapshot_mensual.parquet").write_bytes(b"")
    (tmp_path / "2026-12-09").mkdir()  # no portfolio inside
    assert latest_portfolio(tmp_path).name == "2026-12-04"


def test_render_portfolio() -> None:
    text = render_portfolio(
        PortfolioSummary(
            output_dir="data/synthetic/cartera/2026-12-04",
            clients=3000,
            credits=11000,
            snapshot_rows=150000,
            first_period="2021-01",
            last_period="2025-12",
            files=(),
            last_month_categories={"Normal": 0.92, "CPP": 0.03},
            arrears_over_30=0.055,
        )
    )
    assert "3,000 clientes" in text and "Normal 92.0%" in text and "5.5%" in text


def _metrics(log_loss: float) -> ArrearsMetrics:
    return ArrearsMetrics(
        rows=100,
        log_loss=log_loss,
        bucket_accuracy=0.8,
        category_accuracy=0.9,
        deterioration_rate=0.05,
        deterioration_recall=0.4,
        deterioration_auc=0.85,
        expected_provision=110.0,
        realized_provision=100.0,
    )


def test_render_training_compares_with_the_baseline() -> None:
    summary = ArrearsTrainingSummary(
        trained_at="2026-12-04T10:00:00",
        portfolio_dir="x",
        data_until="2025-12",
        train_until="2024-12",
        test_from="2025-01",
        train_rows=1000,
        test_rows=200,
        model_name="hist_gradient_boosting",
        features=("a",),
        model=_metrics(0.5),
        baseline=_metrics(0.7),
        by_horizon={1: _metrics(0.4)},
        importances=(GroupImportance("clima pronosticado", ("clima_prob_mes",), 0.02),),
        rubro_effect={"cultivo de arroz": 0.12},
    )
    text = render_training(summary)
    assert "0.5000" in text and "0.7000" in text
    assert "+10.0%" in text  # expected vs realized provision
    assert "clima pronosticado" in text and "cultivo de arroz" in text and "+12.0%" in text


def test_render_forecast_filters_by_state() -> None:
    def zone(ubigeo: str, estado: str, gasto: float) -> ZoneForecast:
        return ZoneForecast(
            meses=1,
            data_until="2025-12",
            periodo_desde="2026-01",
            periodo_hasta="2026-01",
            ubigeo=ubigeo,
            departamento="PIURA",
            provincia="PIURA",
            distrito=f"D{ubigeo}",
            latitud=0.0,
            longitud=0.0,
            prob_max=0.8,
            prob_alguna=0.8,
            mes_pico="2026-01",
            estado=estado,
            meses_alerta=1,
            clientes=2,
            creditos=2,
            clientes_afectados=1,
            saldo_capital=1000.0,
            provision_constituida=15.0,
            provision_requerida_esperada=15.0 + gasto,
            gasto_provisiones_esperado=gasto,
        )

    credit = CreditForecast(
        meses=1,
        data_until="2025-12",
        periodo_hasta="2026-01",
        credito_id="CR1",
        cliente_id="CL1",
        nombre_cliente="Rosa Quispe",
        asesor_id="AS",
        agencia_id="AG",
        ubigeo="200101",
        departamento="PIURA",
        provincia="PIURA",
        distrito="PIURA",
        tipo_credito="microempresa",
        rubro_actividad="cultivo de arroz",
        estado_climatico="critico",
        prob_clima_max=0.8,
        saldo_capital=1000.0,
        sk_sin_garantia=1000.0,
        sk_gar_preferida=0.0,
        sk_gar_muy_rapida=0.0,
        sk_gar_autoliquidable=0.0,
        dias_atraso_actual=0,
        categoria_actual="Normal",
        tramo_probable="0",
        dias_atraso_esperados=12.0,
        categoria_esperada="Normal",
        prob_deterioro=0.3,
        afectado=False,
        provision_constituida=15.0,
        provision_requerida_esperada=100.0,
        gasto_provisiones_esperado=85.0,
        prob_tramos=(0.7, 0, 0, 0.3, 0, 0, 0),
    )
    run = ProvisionForecastRun(
        data_until="2025-12",
        generated_at="t",
        max_months=1,
        zone_months=(),
        zones=(zone("200101", "critico", 85.0), zone("130101", "bajo", 5.0)),
        credits=(credit,),
        totals=(
            WindowTotals(
                meses=1,
                periodo_desde="2026-01",
                periodo_hasta="2026-01",
                zonas_por_estado={"critico": 1, "alto": 0, "medio": 0, "bajo": 1},
                clientes=1,
                clientes_afectados=0,
                creditos=1,
                saldo_capital=1000.0,
                provision_constituida=15.0,
                provision_requerida_esperada=100.0,
                gasto_provisiones_esperado=90.0,
                gasto_por_estado={"critico": 85.0, "alto": 0.0, "medio": 0.0, "bajo": 5.0},
            ),
        ),
    )
    text = render_forecast(run, 1, ["critico"], 5)
    assert "GASTO DE PROVISIONES ESPERADO: S/ 90" in text
    assert "D200101" in text and "D130101" not in text
    assert "Rosa Quispe" in text
