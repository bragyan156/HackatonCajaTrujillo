"""``ForecastReaderPort`` over the pronostico_provision_* tables (migration 20261204120000)."""

import json
import time
from collections.abc import Callable
from typing import Any

from core.modules.credit_risk.domain.entities import ProvisionForecastRun
from core.modules.credit_risk.domain.errors import ForecastNotFoundError
from core.modules.credit_risk.infrastructure.adapters.forecast_reader import build_forecast_run
from core.shared.infrastructure.db import Fetch, Rows
from core.shared.infrastructure.refreshing import RefreshingValue, Spawn, spawn_thread

LATEST_RUN_SQL = (
    "select data_until, generated_at, max_months, ventanas, notas"
    " from public.pronostico_provision_corrida order by data_until desc limit 1"
)
# The newest run, inside each query, so a whole read is one round trip.
LATEST_RUN = "(select max(data_until) from public.pronostico_provision_corrida)"

_ZONES_SQL = """
select meses, data_until, periodo_desde, periodo_hasta, ubigeo, departamento, provincia,
       distrito, latitud, longitud, prob_max, prob_alguna, mes_pico, estado, meses_alerta,
       clientes, creditos, clientes_afectados, saldo_capital, provision_constituida,
       provision_requerida_esperada, gasto_provisiones_esperado
from public.pronostico_provision_zona
where data_until = {latest}
order by meses, ubigeo
"""

_MONTHS_SQL = """
select ubigeo, periodo, horizonte, probabilidad, estado
from public.pronostico_provision_zona_mes
where data_until = {latest}
order by ubigeo, periodo
"""

_CREDITS_SQL = """
select meses, data_until, periodo_hasta, codigo_credito as credito_id,
       codigo_cliente as cliente_id, nombre_cliente, codigo_asesor as asesor_id,
       codigo_agencia as agencia_id, ubigeo, departamento, provincia, distrito, tipo_credito,
       rubro_actividad, estado_climatico, prob_clima_max, saldo_capital, sk_sin_garantia,
       sk_gar_preferida, sk_gar_muy_rapida, sk_gar_autoliquidable, dias_atraso_actual,
       categoria_actual, tramo_probable, dias_atraso_esperados, categoria_esperada,
       prob_deterioro, afectado, provision_constituida, provision_requerida_esperada,
       gasto_provisiones_esperado, prob_tramos
from public.pronostico_provision_credito
where data_until = {latest}
order by meses, codigo_credito
"""


def _json(value: object) -> Any:
    return json.loads(value) if isinstance(value, str) else value


def latest_run_summary(rows: Rows) -> dict[str, Any] | None:
    """The rows of ``LATEST_RUN_SQL`` shaped like ``resumen.json``; ``None`` without a run."""
    if not rows:
        return None
    run = rows[0]
    return {
        "data_until": str(run["data_until"]),
        "generated_at": str(run["generated_at"]),
        "max_months": int(run["max_months"]),
        "windows": _json(run["ventanas"]),
        "notes": _json(run["notas"]),
    }


class SqlForecastReader:
    """Reads the newest run once; then serves it from memory and refreshes it in the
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

    def latest(self) -> ProvisionForecastRun:
        return self._value.get()

    def _read(self) -> ProvisionForecastRun:
        rows = self._fetch(
            {
                "corrida": LATEST_RUN_SQL,
                "zonas": _ZONES_SQL.format(latest=LATEST_RUN),
                "meses": _MONTHS_SQL.format(latest=LATEST_RUN),
                "creditos": _CREDITS_SQL.format(latest=LATEST_RUN),
            },
            {},
        )
        summary = latest_run_summary(rows["corrida"])
        if summary is None:
            raise ForecastNotFoundError("database")
        return build_forecast_run(
            summary,
            zones=rows["zonas"],
            months=rows["meses"],
            credits=rows["creditos"],
            output_dir="database",
        )
