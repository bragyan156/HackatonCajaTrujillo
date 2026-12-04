"""``PortfolioReaderPort`` over the database: the portfolio the loader stored (clientes,
asesores, historial_pagos_mensual) joined with the newest stored forecast run."""

import time
from collections.abc import Callable, Sequence
from typing import Any

import polars as pl

from core.modules.credit_risk import LATEST_RUN, LATEST_RUN_SQL, latest_run_summary
from core.modules.portfolio.domain import load_rules
from core.modules.portfolio.domain.entities import CLIENT_WINDOW, PortfolioData
from core.modules.portfolio.domain.errors import PortfolioDataNotFoundError
from core.modules.portfolio.infrastructure.adapters.parquet_portfolio import build_portfolio
from core.shared.infrastructure.db import Fetch
from core.shared.infrastructure.refreshing import RefreshingValue, Spawn, spawn_thread

# Only the portfolio the loader stored carries the portfolio codes the web uses.
_CODED = "a.codigo_agencia is not null and s.codigo_asesor is not null"

_QUERIES = {
    "corrida": LATEST_RUN_SQL,
    "clientes": f"""
select c.codigo_cliente as cliente_id, c.nombre as nombre_cliente, c.rubro_actividad,
       c.tipo_persona, c.tipo_local, a.codigo_agencia as agencia_id,
       s.codigo_asesor as asesor_id, c.latitud::float8 as latitud, c.longitud::float8 as longitud
from public.clientes c
join public.agencias a on a.agencia_id = c.agencia_id
join public.asesores s on s.asesor_id = c.asesor_id
where {_CODED}
""",
    "asesores": f"""
select s.codigo_asesor as asesor_id, a.codigo_agencia as agencia_id, s.nombre as nombre_asesor,
       s.user_id::text as user_id
from public.asesores s
join public.agencias a on a.agencia_id = s.agencia_id
where {_CODED}
order by s.codigo_asesor
""",
    "cuotas": """
select c.codigo_cliente as cliente_id, sum(h.monto_exigible_mes)::float8 as cuota_mensual
from public.historial_pagos_mensual h
join public.creditos cr on cr.credito_id = h.credito_id
join public.clientes c on c.cliente_id = cr.cliente_id
where h.periodo = {latest} and c.codigo_cliente is not null
group by c.codigo_cliente
""",
    "creditos": """
select codigo_cliente as cliente_id, tipo_credito, saldo_capital, dias_atraso_actual,
       categoria_actual, categoria_esperada, dias_atraso_esperados, prob_deterioro,
       estado_climatico, prob_clima_max, afectado, provision_constituida,
       provision_requerida_esperada, gasto_provisiones_esperado, ubigeo, departamento,
       provincia, distrito
from public.pronostico_provision_credito
where data_until = {latest} and meses = :meses
order by codigo_credito
""",
    "tendencia": f"""
select h.periodo, a.codigo_agencia as agencia_id, s.codigo_asesor as asesor_id,
       count(*)::int as creditos, sum(h.saldo_cierre_mes)::float8 as saldo_capital,
       coalesce(sum(h.saldo_cierre_mes) filter (where h.dias_atraso > 0), 0)::float8
         as saldo_con_atraso,
       sum(h.provision_estimada)::float8 as provision_constituida
from public.historial_pagos_mensual h
join public.creditos cr on cr.credito_id = h.credito_id
join public.clientes c on c.cliente_id = cr.cliente_id
join public.agencias a on a.agencia_id = c.agencia_id
join public.asesores s on s.asesor_id = c.asesor_id
where h.saldo_cierre_mes > 0 and {_CODED}
group by h.periodo, a.codigo_agencia, s.codigo_asesor
""",
    "zonas": """
select meses, ubigeo, departamento, provincia, distrito, latitud, longitud, prob_max,
       mes_pico, estado
from public.pronostico_provision_zona
where data_until = {latest}
order by meses, ubigeo
""",
    "meses": """
select ubigeo, periodo, horizonte, probabilidad, estado
from public.pronostico_provision_zona_mes
where data_until = {latest}
order by ubigeo, periodo
""",
}

_COLUMNS = {
    "clientes": (
        "cliente_id", "nombre_cliente", "rubro_actividad", "tipo_persona", "tipo_local",
        "agencia_id", "asesor_id", "latitud", "longitud",
    ),
    "asesores": ("asesor_id", "agencia_id", "nombre_asesor", "user_id"),
    "cuotas": ("cliente_id", "cuota_mensual"),
    "creditos": (
        "cliente_id", "tipo_credito", "saldo_capital", "dias_atraso_actual", "categoria_actual",
        "categoria_esperada", "dias_atraso_esperados", "prob_deterioro", "estado_climatico",
        "prob_clima_max", "afectado", "provision_constituida", "provision_requerida_esperada",
        "gasto_provisiones_esperado", "ubigeo", "departamento", "provincia", "distrito",
    ),
    "tendencia": (
        "periodo", "agencia_id", "asesor_id", "creditos", "saldo_capital", "saldo_con_atraso",
        "provision_constituida",
    ),
    "zonas": (
        "meses", "ubigeo", "departamento", "provincia", "distrito", "latitud", "longitud",
        "prob_max", "mes_pico", "estado",
    ),
    "meses": ("ubigeo", "periodo", "horizonte", "probabilidad", "estado"),
}  # fmt: skip


def _frame(rows: list[dict[str, Any]], columns: Sequence[str]) -> pl.DataFrame:
    if not rows:
        return pl.DataFrame({c: [] for c in columns})
    return pl.DataFrame(rows, infer_schema_length=None).select(columns)


def _in_portfolio_words(rows: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """The schema stores codes; the screens show the portfolio's own words."""
    return [
        {
            **r,
            "rubro_actividad": load_rules.RUBRO_ORIGEN.get(
                r["rubro_actividad"], r["rubro_actividad"]
            ),
            "tipo_persona": load_rules.TIPO_PERSONA_ORIGEN.get(
                r["tipo_persona"], r["tipo_persona"]
            ),
        }
        for r in rows
    ]


class SqlPortfolioReader:
    """Reads the portfolio once; then serves it from memory and refreshes it in the
    background every ``ttl_seconds``."""

    def __init__(
        self,
        fetch: Fetch,
        ttl_seconds: float = 300,
        clock: Callable[[], float] = time.monotonic,
        spawn: Spawn = spawn_thread,
    ) -> None:
        self._fetch = fetch
        self._value = RefreshingValue(self._read, ttl_seconds, clock, spawn)

    def load(self) -> PortfolioData:
        return self._value.get()

    def _read(self) -> PortfolioData:
        queries = {name: sql.replace("{latest}", LATEST_RUN) for name, sql in _QUERIES.items()}
        rows = self._fetch(queries, {"meses": CLIENT_WINDOW})
        summary = latest_run_summary(rows["corrida"])
        if summary is None:
            raise PortfolioDataNotFoundError("database")
        rows["clientes"] = _in_portfolio_words(rows["clientes"])
        frames = {name: _frame(rows[name], _COLUMNS[name]) for name in _COLUMNS}
        return build_portfolio(
            data_until=summary["data_until"],
            generated_at=summary["generated_at"],
            max_months=summary["max_months"],
            clientes=frames["clientes"],
            asesores=frames["asesores"],
            cuotas=frames["cuotas"],
            credits=frames["creditos"],
            trend=frames["tendencia"],
            zones=frames["zonas"],
            months=frames["meses"],
        )
