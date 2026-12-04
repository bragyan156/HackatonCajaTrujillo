"""Credit risk fakes: a small stored forecast built with the real domain rules."""

from typing import Any

import numpy as np

from core.modules.credit_risk import (
    MAX_WINDOW,
    CreditPosition,
    CurrentPortfolio,
    District,
    DistrictOutlook,
    ForecastNotFoundError,
    HorizonRule,
    ModelReportNotFoundError,
    ProvisionForecastRun,
    build_forecast,
)

SAMPLE_DATA_UNTIL = "2025-12"


def _credit(
    n: int, ubigeo: str, asesor: str, agencia: str, rubro: str, saldo: float, dias: int
) -> CreditPosition:
    return CreditPosition(
        credito_id=f"CR{n:07d}",
        cliente_id=f"CL{n:06d}",
        nombre_cliente=f"Cliente {n}",
        asesor_id=asesor,
        agencia_id=agencia,
        ubigeo=ubigeo,
        tipo_credito="microempresa",
        rubro_actividad=rubro,
        saldo_capital=saldo,
        sk_sin_garantia=saldo,
        sk_gar_preferida=0.0,
        sk_gar_muy_rapida=0.0,
        sk_gar_autoliquidable=0.0,
        elegible_planilla=False,
        pignoraticio=False,
        dias_atraso=dias,
        provision_constituida=saldo * (0.01 if dias <= 8 else 0.05),
    )


def sample_forecast_run(generated_at: str = "2026-01-05T08:00:00+00:00") -> ProvisionForecastRun:
    """Three districts (one critical, one calm, one without clients) and four credits, every
    window 1..6, computed by ``build_forecast`` (the same code the worker runs)."""
    districts = [
        (District("130101", "LA LIBERTAD", "TRUJILLO", "TRUJILLO", -8.11, -79.03), 0.85),
        (District("140101", "LAMBAYEQUE", "CHICLAYO", "CHICLAYO", -6.77, -79.84), 0.05),
        (District("150101", "LIMA", "LIMA", "LIMA", -12.05, -77.04), 0.30),
    ]
    rules = tuple(HorizonRule(h, 0.45, 0.17) for h in range(1, MAX_WINDOW + 1))
    outlook = tuple(
        DistrictOutlook(district, tuple(p for _ in range(MAX_WINDOW))) for district, p in districts
    )
    credits = (
        _credit(1, "130101", "AS001", "AG01", "cultivo de arroz", 12_000.0, 0),
        _credit(2, "130101", "AS001", "AG01", "bodega y abarrotes", 5_000.0, 0),
        _credit(3, "130101", "AS002", "AG02", "pesca artesanal", 8_000.0, 12),
        _credit(4, "140101", "AS002", "AG02", "bodega y abarrotes", 3_000.0, 0),
    )
    stays = np.array([0.95, 0.03, 0.01, 0.01, 0.0, 0.0, 0.0])
    worsens = np.array([0.20, 0.10, 0.30, 0.25, 0.10, 0.05, 0.0])
    rows = [worsens, stays, worsens, stays]
    probabilities = {h: np.vstack(rows) for h in range(1, MAX_WINDOW + 1)}
    current = CurrentPortfolio(
        data_until=SAMPLE_DATA_UNTIL,
        credits=credits,
        features={},
        outlook=outlook,
        rules=rules,
    )
    return build_forecast(current, probabilities, generated_at=generated_at)


class InMemoryForecastReader:
    def __init__(self, run: ProvisionForecastRun | None = None) -> None:
        self.run = run

    def latest(self) -> ProvisionForecastRun:
        if self.run is None:
            raise ForecastNotFoundError("memoria")
        return self.run


class InMemoryModelReports:
    def __init__(self, reports: dict[str, Any] | None = None) -> None:
        self.data = reports

    def reports(self) -> dict[str, Any]:
        if self.data is None:
            raise ModelReportNotFoundError("memoria")
        return self.data
