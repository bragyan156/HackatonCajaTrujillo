"""Reading a stored forecast back: parquet round trip, filters and model reports."""

import json
import os
import time
from pathlib import Path

import pytest

from core.modules.credit_risk import (
    ForecastFilters,
    ForecastNotFoundError,
    InvalidForecastQueryError,
    JsonModelReports,
    ModelReportNotFoundError,
    ParquetForecastReader,
    ParquetForecastWriter,
    ProvisionForecastQueryService,
    ZoneNotFoundError,
)
from core.testing import InMemoryModelReports, sample_forecast_run

RUN = sample_forecast_run()


def test_reader_returns_exactly_what_the_writer_stored(tmp_path: Path) -> None:
    reader = ParquetForecastReader(tmp_path)
    with pytest.raises(ForecastNotFoundError):
        reader.latest()
    ParquetForecastWriter().write(RUN, str(tmp_path / RUN.data_until))
    back = reader.latest()
    assert back.data_until == RUN.data_until and back.max_months == RUN.max_months
    assert back.zones == RUN.zones
    assert back.zone_months == RUN.zone_months
    assert back.totals == RUN.totals
    assert [c.credito_id for c in back.credits] == [c.credito_id for c in RUN.credits]
    for got, want in zip(back.credits, RUN.credits, strict=True):
        assert got.prob_tramos == pytest.approx(want.prob_tramos)
        assert got.gasto_provisiones_esperado == pytest.approx(want.gasto_provisiones_esperado)
    assert reader.latest() is back  # cached while nothing changes


def test_reader_picks_the_newest_complete_run(tmp_path: Path) -> None:
    ParquetForecastWriter().write(RUN, str(tmp_path / "2025-11"))
    (tmp_path / "2026-01").mkdir()  # incomplete: no files
    ParquetForecastWriter().write(RUN, str(tmp_path / "2025-12"))
    reader = ParquetForecastReader(tmp_path)
    assert reader.latest().output_dir.endswith("2025-12")
    first = reader.latest()
    summary = tmp_path / "2025-12" / "resumen.json"
    later = time.time() + 5
    os.utime(summary, (later, later))
    assert reader.latest() is not first  # the worker wrote again: read again


def test_filters_and_errors() -> None:
    service = ProvisionForecastQueryService(_Reader(), InMemoryModelReports({"x": 1}))
    _, totals = service.summary(ForecastFilters(meses=2))
    assert totals == RUN.totals_for(2)
    _, only_rice = service.summary(ForecastFilters(meses=2, rubro="CULTIVO DE ARROZ"))
    assert (only_rice.clientes, only_rice.creditos) == (1, 1)  # case does not matter
    zones = service.zones(ForecastFilters(meses=2, departamento="lima"))
    assert [z.ubigeo for z in zones] == ["150101"] and zones[0].clientes == 0
    assert (
        service.zones(ForecastFilters(meses=2, departamento="lima", solo_con_clientes=True)) == []
    )
    page = service.credits(ForecastFilters(meses=6, tipo_credito="microempresa"), limit=1)
    assert page.total == 4 and len(page.items) == 1
    assert service.model_reports() == {"x": 1}
    with pytest.raises(InvalidForecastQueryError):
        service.zones(ForecastFilters(meses=7))
    with pytest.raises(InvalidForecastQueryError):
        service.zones(ForecastFilters(meses=1, estados=("rojo",)))
    with pytest.raises(InvalidForecastQueryError):
        service.credits(ForecastFilters(meses=1), order="nombre")
    with pytest.raises(ZoneNotFoundError):
        service.zone("010101", 1)


def test_model_reports_read_the_saved_json(tmp_path: Path) -> None:
    arrears, climate = tmp_path / "arrears", tmp_path / "models" / "risk_forecast"
    reports = JsonModelReports(arrears, climate)
    with pytest.raises(ModelReportNotFoundError):
        reports.reports()
    arrears.mkdir(parents=True)
    climate.mkdir(parents=True)
    (arrears / "arrears_model.json").write_text(json.dumps({"model_name": "lightgbm"}), "utf-8")
    experiment = tmp_path / "exp"
    experiment.mkdir()
    (experiment / "shap_top15.csv").write_text("feature,mean_abs_shap\nlluvia,0.4\n", "utf-8")
    for h in (2, 1, 10):
        (climate / f"h{h}.json").write_text(
            json.dumps({"horizon": h, "experiment_dir": str(experiment)}), "utf-8"
        )
    out = reports.reports()
    assert out["atraso"] == {"model_name": "lightgbm"}
    assert [r["horizon"] for r in out["clima"]] == [1, 2, 10]
    assert out["clima"][0]["shap_top15"] == [{"feature": "lluvia", "mean_abs_shap": "0.4"}]


class _Reader:
    def latest(self):  # type: ignore[no-untyped-def]
        return RUN
