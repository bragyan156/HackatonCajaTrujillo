from pathlib import Path

import pytest

from core.modules.portfolio import CarteraLoadSummary
from worker.load_portfolio_db import latest_forecast, parse_args, render


def test_defaults_are_a_trial_run_over_the_latest_data() -> None:
    args = parse_args([])
    assert args.confirmar is False
    assert (args.cartera, args.pronostico, args.dataset) == (None, None, None)
    assert args.carteras == Path("data/synthetic/cartera")
    assert args.pronosticos == Path("data/predictions/provisiones")
    assert args.datasets == Path("data/processed/risk_dataset")
    assert parse_args(["--confirmar"]).confirmar is True
    assert parse_args(["--", "--confirmar"]).confirmar is True


def test_latest_forecast_is_the_newest_folder_with_a_summary(tmp_path: Path) -> None:
    for name, complete in (("2025-11", True), ("2025-12", True), ("2026-01", False)):
        (tmp_path / name).mkdir()
        if complete:
            (tmp_path / name / "resumen.json").write_text("{}")
    assert latest_forecast(tmp_path) == tmp_path / "2025-12"
    with pytest.raises(SystemExit):
        latest_forecast(tmp_path / "2026-01")


def test_render_says_whether_it_saved() -> None:
    filas = {"clientes": 3000, "historial_pagos_mensual": 155542}
    trial = render(CarteraLoadSummary(corte="2025-12", filas=filas, confirmado=False))
    assert trial.splitlines() == [
        "Prueba sin guardar (se revirtió todo; usa --confirmar para guardar). "
        "Último mes de datos: 2025-12",
        "  clientes                     3,000",
        "  historial_pagos_mensual    155,542",
    ]
    saved = render(CarteraLoadSummary(corte="2025-12", filas=filas, confirmado=True))
    assert saved.startswith("Cartera cargada en la base de datos. Último mes de datos: 2025-12")
