"""Reading a stored provision forecast: the filters of the map and of the client list.

The forecast is computed once for every window (1..6 months); these functions only select and
re-add what was stored, so the screens answer fast and always agree with each other.
"""

from collections import defaultdict
from dataclasses import dataclass, replace

from core.modules.credit_risk.domain.climate import ClimateState
from core.modules.credit_risk.domain.entities import (
    CreditForecast,
    ProvisionForecastRun,
    WindowTotals,
    ZoneForecast,
    ZoneMonth,
)
from core.modules.credit_risk.domain.errors import InvalidForecastQueryError, ZoneNotFoundError
from core.modules.credit_risk.domain.forecast import NO_DATA_STATE

STATES: tuple[str, ...] = (*(s.label for s in reversed(ClimateState)), NO_DATA_STATE)
CREDIT_ORDER: dict[str, str] = {
    "gasto": "gasto_provisiones_esperado",
    "prob_deterioro": "prob_deterioro",
    "saldo": "saldo_capital",
    "dias_atraso": "dias_atraso_esperados",
    "prob_clima": "prob_clima_max",
}


@dataclass(frozen=True, slots=True)
class ForecastFilters:
    """What the user picked. Empty fields do not filter.

    ``estados`` filters by the climate state of the district over the window. Filters about
    credits (adviser, agency, activity, credit type, only affected) also re-add the client
    figures of each district from the matching credits only.
    """

    meses: int
    estados: tuple[str, ...] = ()
    departamento: str | None = None
    provincia: str | None = None
    ubigeo: str | None = None
    asesor_id: str | None = None
    agencia_id: str | None = None
    rubro: str | None = None
    tipo_credito: str | None = None
    solo_afectados: bool = False
    solo_con_clientes: bool = False

    @property
    def filters_credits(self) -> bool:
        return bool(
            self.asesor_id
            or self.agencia_id
            or self.rubro
            or self.tipo_credito
            or self.solo_afectados
        )


@dataclass(frozen=True, slots=True)
class CreditPage:
    items: tuple[CreditForecast, ...]
    total: int
    limit: int
    offset: int
    clientes: int
    gasto_provisiones_esperado: float


def _same(value: str, wanted: str | None) -> bool:
    return wanted is None or value.casefold() == wanted.casefold()


def check_query(run: ProvisionForecastRun, filters: ForecastFilters) -> None:
    if not 1 <= filters.meses <= run.max_months:
        raise InvalidForecastQueryError(
            f"meses debe estar entre 1 y {run.max_months} (se pidió {filters.meses})"
        )
    unknown = [s for s in filters.estados if s not in STATES]
    if unknown:
        raise InvalidForecastQueryError(
            f"estado desconocido: {', '.join(unknown)} (usa {', '.join(STATES)})"
        )


def zone_matches(zone: ZoneForecast, filters: ForecastFilters) -> bool:
    return (
        zone.meses == filters.meses
        and (not filters.estados or zone.estado in filters.estados)
        and _same(zone.departamento, filters.departamento)
        and _same(zone.provincia, filters.provincia)
        and (filters.ubigeo is None or zone.ubigeo == filters.ubigeo)
    )


def credit_matches(credit: CreditForecast, filters: ForecastFilters) -> bool:
    return (
        credit.meses == filters.meses
        and (not filters.estados or credit.estado_climatico in filters.estados)
        and _same(credit.departamento, filters.departamento)
        and _same(credit.provincia, filters.provincia)
        and (filters.ubigeo is None or credit.ubigeo == filters.ubigeo)
        and (filters.asesor_id is None or credit.asesor_id == filters.asesor_id)
        and (filters.agencia_id is None or credit.agencia_id == filters.agencia_id)
        and _same(credit.rubro_actividad, filters.rubro)
        and _same(credit.tipo_credito, filters.tipo_credito)
        and (not filters.solo_afectados or credit.afectado)
    )


def select_credits(run: ProvisionForecastRun, filters: ForecastFilters) -> list[CreditForecast]:
    check_query(run, filters)
    return [c for c in run.credits if credit_matches(c, filters)]


def _with_credits(zone: ZoneForecast, credits: list[CreditForecast]) -> ZoneForecast:
    constituted = sum(c.provision_constituida for c in credits)
    required = sum(c.provision_requerida_esperada for c in credits)
    return replace(
        zone,
        clientes=len({c.cliente_id for c in credits}),
        creditos=len(credits),
        clientes_afectados=len({c.cliente_id for c in credits if c.afectado}),
        saldo_capital=sum(c.saldo_capital for c in credits),
        provision_constituida=constituted,
        provision_requerida_esperada=required,
        gasto_provisiones_esperado=required - constituted,
    )


def select_zones(run: ProvisionForecastRun, filters: ForecastFilters) -> list[ZoneForecast]:
    """Districts of the window (all of them unless filtered), ordered by expected expense."""
    check_query(run, filters)
    zones = [z for z in run.zones if zone_matches(z, filters)]
    if filters.filters_credits:
        by_zone: dict[str, list[CreditForecast]] = defaultdict(list)
        for credit in select_credits(run, filters):
            by_zone[credit.ubigeo].append(credit)
        zones = [_with_credits(z, by_zone.get(z.ubigeo, [])) for z in zones]
    if filters.solo_con_clientes or filters.filters_credits:
        zones = [z for z in zones if z.creditos > 0]
    return sorted(zones, key=lambda z: (-z.gasto_provisiones_esperado, -z.prob_max, z.ubigeo))


def window_totals(run: ProvisionForecastRun, filters: ForecastFilters) -> WindowTotals:
    """The stored totals when nothing is filtered; otherwise re-added from what matches."""
    check_query(run, filters)
    stored = run.totals_for(filters.meses)
    unfiltered = filters == ForecastFilters(meses=filters.meses)
    if unfiltered:
        return stored
    zones = select_zones(run, filters)
    credits = select_credits(run, filters)
    by_state = dict.fromkeys(stored.zonas_por_estado, 0)
    expense_by_state = dict.fromkeys(stored.gasto_por_estado, 0.0)
    for zone in zones:
        by_state[zone.estado] = by_state.get(zone.estado, 0) + 1
        expense_by_state[zone.estado] = (
            expense_by_state.get(zone.estado, 0.0) + zone.gasto_provisiones_esperado
        )
    constituted = sum(c.provision_constituida for c in credits)
    required = sum(c.provision_requerida_esperada for c in credits)
    return WindowTotals(
        meses=filters.meses,
        periodo_desde=stored.periodo_desde,
        periodo_hasta=stored.periodo_hasta,
        zonas_por_estado=by_state,
        clientes=len({c.cliente_id for c in credits}),
        clientes_afectados=len({c.cliente_id for c in credits if c.afectado}),
        creditos=len(credits),
        saldo_capital=sum(c.saldo_capital for c in credits),
        provision_constituida=constituted,
        provision_requerida_esperada=required,
        gasto_provisiones_esperado=required - constituted,
        gasto_por_estado=expense_by_state,
    )


def credit_page(
    run: ProvisionForecastRun,
    filters: ForecastFilters,
    *,
    order: str = "gasto",
    limit: int = 50,
    offset: int = 0,
) -> CreditPage:
    if order not in CREDIT_ORDER:
        raise InvalidForecastQueryError(
            f"orden desconocido: {order} (usa {', '.join(CREDIT_ORDER)})"
        )
    if limit < 1 or offset < 0:
        raise InvalidForecastQueryError("limit debe ser >= 1 y offset >= 0")
    credits = select_credits(run, filters)
    key = CREDIT_ORDER[order]
    credits.sort(key=lambda c: (-float(getattr(c, key)), c.credito_id))
    return CreditPage(
        items=tuple(credits[offset : offset + limit]),
        total=len(credits),
        limit=limit,
        offset=offset,
        clientes=len({c.cliente_id for c in credits}),
        gasto_provisiones_esperado=sum(c.gasto_provisiones_esperado for c in credits),
    )


@dataclass(frozen=True, slots=True)
class ZoneDetail:
    """A district over the window plus its month-by-month climate probability (1..6)."""

    zone: ZoneForecast
    months: tuple[ZoneMonth, ...]


@dataclass(frozen=True, slots=True)
class ForecastOptions:
    """Values the filters can take, read from the stored forecast."""

    data_until: str
    generated_at: str
    max_months: int
    estados: tuple[str, ...]
    departamentos: tuple[str, ...]
    agencias: tuple[str, ...]
    asesores: tuple[tuple[str, str], ...]  # (asesor_id, agencia_id)
    rubros: tuple[str, ...]
    tipos_credito: tuple[str, ...]


def zone_detail(run: ProvisionForecastRun, ubigeo: str, meses: int) -> ZoneDetail:
    check_query(run, ForecastFilters(meses=meses))
    zone = next((z for z in run.zones if z.meses == meses and z.ubigeo == ubigeo), None)
    if zone is None:
        raise ZoneNotFoundError(ubigeo)
    months = tuple(
        sorted(
            (m for m in run.zone_months if m.ubigeo == ubigeo and m.horizonte <= run.max_months),
            key=lambda m: m.horizonte,
        )
    )
    return ZoneDetail(zone=zone, months=months)


def forecast_options(run: ProvisionForecastRun) -> ForecastOptions:
    return ForecastOptions(
        data_until=run.data_until,
        generated_at=run.generated_at,
        max_months=run.max_months,
        estados=STATES,
        departamentos=tuple(sorted({z.departamento for z in run.zones})),
        agencias=tuple(sorted({c.agencia_id for c in run.credits})),
        asesores=tuple(sorted({(c.asesor_id, c.agencia_id) for c in run.credits})),
        rubros=tuple(sorted({c.rubro_actividad for c in run.credits})),
        tipos_credito=tuple(sorted({c.tipo_credito for c in run.credits})),
    )
