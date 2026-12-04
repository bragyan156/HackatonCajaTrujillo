from pathlib import Path

import pytest

from core.modules.risk_model import DistrictForecast
from worker.forecast_risk import parse_args as forecast_args
from worker.forecast_risk import render
from worker.train_risk_forecast import parse_args as train_args


def test_train_defaults_cover_every_horizon() -> None:
    args = train_args([])
    assert args.horizons == [1, 2, 3, 4, 5, 6]
    assert args.trials == 8
    assert args.models == Path("data/models/risk_forecast")
    with pytest.raises(SystemExit):
        train_args(["--horizons", "7"])
    with pytest.raises(SystemExit):
        train_args(["--trials", "0"])


def test_forecast_needs_a_month_and_districts_or_top() -> None:
    args = forecast_args(["--mes", "2026-02", "--distritos", "010101", "150101"])
    assert (args.mes, args.distritos, args.top) == ("2026-02", ["010101", "150101"], None)
    assert forecast_args(["--mes", "2026-01", "--top", "5"]).top == 5
    with pytest.raises(SystemExit):
        forecast_args(["--mes", "2026-01"])
    with pytest.raises(SystemExit):
        forecast_args(["--mes", "2026-01", "--top", "5", "--distritos", "010101"])


def test_render_shows_probability_and_level() -> None:
    forecast = DistrictForecast(
        ubigeo="010101",
        departamento="AMAZONAS",
        provincia="CHACHAPOYAS",
        distrito="CHACHAPOYAS",
        target_period="2026-02",
        data_until="2025-12",
        horizon=2,
        probability=0.43,
        level="alto",
        alert=True,
        alert_threshold=0.35,
        base_rate=0.17,
    )
    text = render([forecast])
    assert "2026-02" in text and "2025-12" in text
    assert "43%" in text
    assert "ALTO" in text
    assert render([]) == "Sin resultados."
