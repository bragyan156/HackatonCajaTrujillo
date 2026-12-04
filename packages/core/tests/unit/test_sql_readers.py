"""The database readers of the portfolio and the provision forecast, over a fake ``fetch``."""

import json
from collections.abc import Mapping
from typing import Any

import pytest

from core.modules.credit_risk import ForecastNotFoundError, SqlForecastReader
from core.modules.portfolio import CLIENT_WINDOW, PortfolioDataNotFoundError, SqlPortfolioReader

RUN = {
    "data_until": "2025-12",
    "generated_at": "2026-12-04T07:06:00+00:00",
    "max_months": 6,
    # asyncpg hands jsonb back as text.
    "ventanas": json.dumps(
        [
            {
                "meses": 1,
                "periodo_desde": "2026-01",
                "periodo_hasta": "2026-01",
                "zonas_por_estado": {"critico": 1},
                "clientes": 1,
                "clientes_afectados": 1,
                "creditos": 1,
                "saldo_capital": 4600.0,
                "provision_constituida": 1150.0,
                "provision_requerida_esperada": 1270.5,
                "gasto_provisiones_esperado": 120.5,
                "gasto_por_estado": {"critico": 120.5},
            }
        ]
    ),
    "notas": "[]",
}
ZONE = {
    "meses": 1,
    "data_until": "2025-12",
    "periodo_desde": "2026-01",
    "periodo_hasta": "2026-01",
    "ubigeo": "130101",
    "departamento": "LA LIBERTAD",
    "provincia": "TRUJILLO",
    "distrito": "TRUJILLO",
    "latitud": -8.1,
    "longitud": -79.0,
    "prob_max": 0.8,
    "prob_alguna": 0.8,
    "mes_pico": "2026-01",
    "estado": "critico",
    "meses_alerta": 1,
    "clientes": 1,
    "creditos": 1,
    "clientes_afectados": 1,
    "saldo_capital": 4600.0,
    "provision_constituida": 1150.0,
    "provision_requerida_esperada": 1270.5,
    "gasto_provisiones_esperado": 120.5,
}
MONTH = {
    "ubigeo": "130101",
    "periodo": "2026-01",
    "horizonte": 1,
    "probabilidad": 0.8,
    "estado": "critico",
}
CREDIT = {
    "meses": CLIENT_WINDOW,
    "data_until": "2025-12",
    "periodo_hasta": "2026-03",
    "credito_id": "CR0000001",
    "cliente_id": "CL000001",
    "nombre_cliente": "Rosa Quispe",
    "asesor_id": "AS-1301-01",
    "agencia_id": "AG-1301",
    "ubigeo": "130101",
    "departamento": "LA LIBERTAD",
    "provincia": "TRUJILLO",
    "distrito": "TRUJILLO",
    "tipo_credito": "microempresa",
    "rubro_actividad": "cultivo de arroz",
    "estado_climatico": "critico",
    "prob_clima_max": 0.8,
    "saldo_capital": 4600.0,
    "sk_sin_garantia": 3600.0,
    "sk_gar_preferida": 1000.0,
    "sk_gar_muy_rapida": 0.0,
    "sk_gar_autoliquidable": 0.0,
    "dias_atraso_actual": 31,
    "categoria_actual": "Deficiente",
    "tramo_probable": "31-60",
    "dias_atraso_esperados": 40.0,
    "categoria_esperada": "Deficiente",
    "prob_deterioro": 0.3,
    "afectado": True,
    "provision_constituida": 1150.0,
    "provision_requerida_esperada": 1270.5,
    "gasto_provisiones_esperado": 120.5,
    "prob_tramos": [0.1, 0.1, 0.1, 0.4, 0.2, 0.05, 0.05],
}


class FakeDatabase:
    """Answers each named query with fixed rows and records what was asked."""

    def __init__(self, tables: Mapping[str, list[dict[str, Any]]]) -> None:
        self.tables = tables
        self.calls: list[tuple[tuple[str, ...], dict[str, object]]] = []

    def __call__(
        self, queries: Mapping[str, str], params: Mapping[str, object]
    ) -> dict[str, list[dict[str, Any]]]:
        self.calls.append((tuple(queries), dict(params)))
        for sql in queries.values():
            assert sql.lstrip().lower().startswith("select")
        return {name: [dict(r) for r in self.tables.get(name, [])] for name in queries}


class Clock:
    def __init__(self) -> None:
        self.now = 0.0

    def __call__(self) -> float:
        return self.now


# --- forecast --------------------------------------------------------------------------


def _forecast_db() -> FakeDatabase:
    return FakeDatabase({"corrida": [RUN], "zonas": [ZONE], "meses": [MONTH], "creditos": [CREDIT]})


def test_forecast_reader_builds_the_latest_run() -> None:
    db = _forecast_db()
    run = SqlForecastReader(db).latest()

    assert (run.data_until, run.generated_at, run.max_months) == (
        "2025-12",
        "2026-12-04T07:06:00+00:00",
        6,
    )
    assert run.totals_for(1).gasto_por_estado == {"critico": 120.5}
    [zone] = run.zones
    assert (zone.ubigeo, zone.estado, zone.prob_max) == ("130101", "critico", 0.8)
    [month] = run.zone_months
    assert (month.periodo, month.horizonte) == ("2026-01", 1)
    [credit] = run.credits
    assert (credit.credito_id, credit.cliente_id, credit.agencia_id) == (
        "CR0000001",
        "CL000001",
        "AG-1301",
    )
    assert credit.prob_tramos == (0.1, 0.1, 0.1, 0.4, 0.2, 0.05, 0.05)
    # One round trip: the newest run is picked inside the queries.
    assert db.calls == [(("corrida", "zonas", "meses", "creditos"), {})]


def test_forecast_reader_caches_for_its_ttl_then_refreshes() -> None:
    db, clock = _forecast_db(), Clock()
    reader = SqlForecastReader(db, ttl_seconds=300, clock=clock, spawn=lambda f: f())
    first = reader.latest()
    clock.now = 299
    assert reader.latest() is first
    assert len(db.calls) == 1
    clock.now = 301
    reader.latest()
    assert len(db.calls) == 2
    assert reader.latest() is not first


def test_forecast_reader_without_a_run_raises() -> None:
    with pytest.raises(ForecastNotFoundError):
        SqlForecastReader(FakeDatabase({})).latest()


# --- portfolio -------------------------------------------------------------------------


def _portfolio_db() -> FakeDatabase:
    client_credit = {
        k: CREDIT[k]
        for k in (
            "tipo_credito",
            "saldo_capital",
            "dias_atraso_actual",
            "categoria_actual",
            "categoria_esperada",
            "dias_atraso_esperados",
            "prob_deterioro",
            "estado_climatico",
            "prob_clima_max",
            "afectado",
            "provision_constituida",
            "provision_requerida_esperada",
            "gasto_provisiones_esperado",
            "ubigeo",
            "departamento",
            "provincia",
            "distrito",
        )
    }
    return FakeDatabase(
        {
            "corrida": [RUN],
            "clientes": [
                {
                    "cliente_id": "CL000001",
                    "nombre_cliente": "Rosa Quispe",
                    "rubro_actividad": "cultivo_arroz",
                    "tipo_persona": "natural_dependiente",
                    "tipo_local": "propio",
                    "agencia_id": "AG-1301",
                    "asesor_id": "AS-1301-01",
                    "latitud": -8.11,
                    "longitud": -79.02,
                }
            ],
            "asesores": [
                {
                    "asesor_id": "AS-1301-01",
                    "agencia_id": "AG-1301",
                    "nombre_asesor": "Ana Ruiz",
                    "user_id": "00000000-0000-0000-0000-0000000000aa",
                }
            ],
            "cuotas": [{"cliente_id": "CL000001", "cuota_mensual": 450.0}],
            "creditos": [{"cliente_id": "CL000001", **client_credit}],
            "tendencia": [
                {
                    "periodo": "2025-12",
                    "agencia_id": "AG-1301",
                    "asesor_id": "AS-1301-01",
                    "creditos": 1,
                    "saldo_capital": 4600.0,
                    "saldo_con_atraso": 4600.0,
                    "provision_constituida": 1150.0,
                }
            ],
            "zonas": [ZONE],
            "meses": [MONTH],
        }
    )


def test_portfolio_reader_builds_the_portfolio_from_the_database() -> None:
    db = _portfolio_db()
    data = SqlPortfolioReader(db).load()

    assert (data.data_until, data.max_months) == ("2025-12", 6)
    [client] = data.clients
    assert (client.cliente_id, client.nombre, client.agencia_id, client.asesor_id) == (
        "CL000001",
        "Rosa Quispe",
        "AG-1301",
        "AS-1301-01",
    )
    # Back to the portfolio's own words, as the parquet files have them.
    assert (client.rubro, client.tipo_persona, client.tipo_local) == (
        "cultivo de arroz",
        "dependiente",
        "propio",
    )
    assert (client.cuota_mensual, client.creditos, client.categoria) == (450.0, 1, "Deficiente")
    assert (client.estado_climatico, client.afectado) == ("critico", True)
    [advisor] = data.advisors
    assert (advisor.asesor_id, advisor.nombre, advisor.user_id) == (
        "AS-1301-01",
        "Ana Ruiz",
        "00000000-0000-0000-0000-0000000000aa",
    )
    [trend] = data.trend
    assert (trend.periodo, trend.saldo_con_atraso) == ("2025-12", 4600.0)
    [outlook] = data.outlooks
    assert (outlook.ubigeo, outlook.estado) == ("130101", "critico")
    [month] = data.months
    assert month.probabilidad == 0.8
    assert db.calls == [
        (
            (
                "corrida",
                "clientes",
                "asesores",
                "cuotas",
                "creditos",
                "tendencia",
                "zonas",
                "meses",
            ),
            {"meses": CLIENT_WINDOW},
        )
    ]


def test_portfolio_reader_keeps_unknown_rubros_as_stored() -> None:
    db = _portfolio_db()
    db.tables["clientes"][0]["rubro_actividad"] = "farmacia"  # a team seed rubro
    [client] = SqlPortfolioReader(db).load().clients
    assert client.rubro == "farmacia"


def test_portfolio_reader_caches_and_reports_missing_data() -> None:
    db, clock = _portfolio_db(), Clock()
    reader = SqlPortfolioReader(db, ttl_seconds=60, clock=clock)
    assert reader.load() is reader.load()
    assert len(db.calls) == 1
    with pytest.raises(PortfolioDataNotFoundError):
        SqlPortfolioReader(FakeDatabase({})).load()
