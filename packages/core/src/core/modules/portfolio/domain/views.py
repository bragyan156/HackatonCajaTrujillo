"""Pure functions from the loaded portfolio to what each screen shows."""

from collections import defaultdict
from collections.abc import Iterable

from core.modules.portfolio.domain.entities import (
    ALERT_STATES,
    RISK_ORDER,
    Advisor,
    AdvisorSummary,
    AgencyOutlook,
    AgencySummary,
    Client,
    ClimateAlert,
    DistrictOutlook,
    Monitor,
    MonthPoint,
    PortfolioConfig,
    PortfolioData,
    Profile,
    TrendPoint,
    Viewer,
    Workspace,
)
from core.modules.portfolio.domain.errors import (
    AdvisorNotFoundError,
    InvalidMonitorWindowError,
)

TREND_MONTHS = 12
MAX_ALERTS = 8


def _title(text: str) -> str:
    return " ".join(w.capitalize() for w in text.split())


def agency_name(clients: Iterable[Client], agencia_id: str) -> str:
    """Agencies are named after the province of most of their clients (AG-1301 -> Trujillo)."""
    counts: dict[str, int] = defaultdict(int)
    for c in clients:
        if c.agencia_id == agencia_id:
            counts[c.provincia] += 1
    return _title(max(counts, key=lambda p: counts[p])) if counts else agencia_id


def _advisor(data: PortfolioData, asesor_id: str) -> Advisor:
    for a in data.advisors:
        if a.asesor_id == asesor_id:
            return a
    raise AdvisorNotFoundError(asesor_id)


def scoped_clients(data: PortfolioData, config: PortfolioConfig, viewer: Viewer) -> list[Client]:
    if viewer is Viewer.ADVISOR:
        _advisor(data, config.demo_advisor_id)
        return [c for c in data.clients if c.asesor_id == config.demo_advisor_id]
    zone = set(config.zone_departments)
    return [c for c in data.clients if c.departamento in zone]


def profile(data: PortfolioData, config: PortfolioConfig, viewer: Viewer) -> Profile:
    clients = scoped_clients(data, config, viewer)
    if viewer is Viewer.ADVISOR:
        advisor = _advisor(data, config.demo_advisor_id)
        agencia = agency_name(data.clients, advisor.agencia_id)
        return Profile(
            perfil=viewer,
            nombre=advisor.nombre,
            cargo="Asesor de negocios",
            ambito=f"{agencia} · {len(clients)} clientes",
            asesor_id=advisor.asesor_id,
            agencia_id=advisor.agencia_id,
        )
    agencies = {c.agencia_id for c in clients}
    return Profile(
        perfil=viewer,
        nombre=config.manager_name,
        cargo="Jefatura de zona",
        ambito=f"{config.zone_name} · {len(agencies)} agencias",
        asesor_id=None,
        agencia_id=None,
    )


def _levels(clients: Iterable[Client]) -> dict[str, int]:
    counts = {level.value: 0 for level in RISK_ORDER}
    for c in clients:
        counts[c.nivel_riesgo.value] += 1
    return counts


def _outlooks(data: PortfolioData, meses: int) -> dict[str, DistrictOutlook]:
    return {o.ubigeo: o for o in data.outlooks if o.meses == meses}


def _agency_location(
    agencia_id: str, clients: list[Client], outlooks: dict[str, DistrictOutlook]
) -> tuple[str, float, float]:
    """The district of the province capital (AG-1301 -> 130101), else the clients' centroid."""
    capital = f"{agencia_id.removeprefix('AG-')}01"
    if capital in outlooks:
        o = outlooks[capital]
        return capital, o.latitud, o.longitud
    lat = sum(c.latitud for c in clients) / len(clients)
    lon = sum(c.longitud for c in clients) / len(clients)
    return clients[0].ubigeo, lat, lon


def agencies(data: PortfolioData, clients: list[Client]) -> tuple[AgencySummary, ...]:
    by_agency: dict[str, list[Client]] = defaultdict(list)
    for c in clients:
        by_agency[c.agencia_id].append(c)
    latest = _latest_trend(data)
    outlooks = _outlooks(data, 1)
    result = []
    for agencia_id in sorted(by_agency):
        group = by_agency[agencia_id]
        ubigeo, lat, lon = _agency_location(agencia_id, group, outlooks)
        first = group[0]
        result.append(
            AgencySummary(
                agencia_id=agencia_id,
                nombre=agency_name(data.clients, agencia_id),
                departamento=first.departamento,
                provincia=first.provincia,
                ubigeo=ubigeo,
                latitud=lat,
                longitud=lon,
                asesores=len({c.asesor_id for c in group}),
                clientes=len(group),
                creditos=sum(c.creditos for c in group),
                saldo_capital=sum(c.saldo_capital for c in group),
                saldo_con_atraso=latest.get(agencia_id, 0.0),
                clientes_por_nivel=_levels(group),
                clientes_afectados=sum(1 for c in group if c.afectado),
                provision_constituida=sum(c.provision_constituida for c in group),
                gasto_provisiones_esperado=sum(c.gasto_provisiones_esperado for c in group),
            )
        )
    return tuple(result)


def _latest_trend(data: PortfolioData) -> dict[str, float]:
    """Balance with arrears per agency in the last month."""
    totals: dict[str, float] = defaultdict(float)
    for row in data.trend:
        if row.periodo == data.data_until:
            totals[row.agencia_id] += row.saldo_con_atraso
    return totals


def advisors(data: PortfolioData, clients: list[Client]) -> tuple[AdvisorSummary, ...]:
    by_advisor: dict[str, list[Client]] = defaultdict(list)
    for c in clients:
        by_advisor[c.asesor_id].append(c)
    names = {a.asesor_id: a for a in data.advisors}
    result = []
    for asesor_id in sorted(by_advisor):
        group = by_advisor[asesor_id]
        advisor = names.get(asesor_id)
        agencia_id = advisor.agencia_id if advisor else group[0].agencia_id
        result.append(
            AdvisorSummary(
                asesor_id=asesor_id,
                nombre=advisor.nombre if advisor else asesor_id,
                agencia_id=agencia_id,
                agencia=agency_name(data.clients, agencia_id),
                clientes=len(group),
                saldo_capital=sum(c.saldo_capital for c in group),
                clientes_por_nivel=_levels(group),
                clientes_afectados=sum(1 for c in group if c.afectado),
                gasto_provisiones_esperado=sum(c.gasto_provisiones_esperado for c in group),
            )
        )
    return tuple(result)


def workspace(data: PortfolioData, config: PortfolioConfig, viewer: Viewer) -> Workspace:
    clients = scoped_clients(data, config, viewer)
    return Workspace(
        data_until=data.data_until,
        generated_at=data.generated_at,
        zone_name=config.zone_name,
        profile=profile(data, config, viewer),
        agencies=agencies(data, clients),
        advisors=advisors(data, clients),
    )


def trend(
    data: PortfolioData, config: PortfolioConfig, viewer: Viewer, agencia_id: str | None = None
) -> tuple[TrendPoint, ...]:
    """The last ``TREND_MONTHS`` monthly stocks of the visible portfolio (or one agency)."""
    clients = scoped_clients(data, config, viewer)
    advisors_in_scope = {c.asesor_id for c in clients}
    sums: dict[str, list[float]] = defaultdict(lambda: [0.0, 0.0, 0.0, 0.0])
    for row in data.trend:
        if row.asesor_id not in advisors_in_scope:
            continue
        if agencia_id is not None and row.agencia_id != agencia_id:
            continue
        s = sums[row.periodo]
        s[0] += row.creditos
        s[1] += row.saldo_capital
        s[2] += row.saldo_con_atraso
        s[3] += row.provision_constituida
    periods = sorted(p for p in sums if p <= data.data_until)[-TREND_MONTHS:]
    return tuple(
        TrendPoint(
            periodo=p,
            creditos=int(sums[p][0]),
            saldo_capital=sums[p][1],
            saldo_con_atraso=sums[p][2],
            provision_constituida=sums[p][3],
        )
        for p in periods
    )


def _confidence(meses: int) -> str:
    """The rainfall model loses skill with the horizon (see the model report)."""
    return "alta" if meses <= 1 else "media" if meses <= 3 else "baja"


def monitor(data: PortfolioData, config: PortfolioConfig, viewer: Viewer, meses: int) -> Monitor:
    if not 1 <= meses <= data.max_months:
        raise InvalidMonitorWindowError(meses, data.max_months)
    clients = scoped_clients(data, config, viewer)
    outlooks = _outlooks(data, meses)
    by_agency: dict[str, list[Client]] = defaultdict(list)
    for c in clients:
        by_agency[c.agencia_id].append(c)
    month_probs: dict[tuple[str, int], float] = {
        (m.ubigeo, m.horizonte): m.probabilidad for m in data.months if m.horizonte <= meses
    }
    periods = sorted({(m.horizonte, m.periodo) for m in data.months if m.horizonte <= meses})

    result = []
    for agencia_id in sorted(by_agency):
        group = by_agency[agencia_id]
        districts = {c.ubigeo for c in group if c.ubigeo in outlooks}
        exposed = [
            c for c in group if outlooks.get(c.ubigeo) and outlooks[c.ubigeo].estado in ALERT_STATES
        ]
        ubigeo, lat, lon = _agency_location(agencia_id, group, _outlooks(data, 1))
        peak = max((outlooks[u] for u in districts), key=lambda o: o.prob_max, default=None)
        result.append(
            AgencyOutlook(
                agencia_id=agencia_id,
                nombre=agency_name(data.clients, agencia_id),
                ubigeo=ubigeo,
                latitud=lat,
                longitud=lon,
                prob_max=peak.prob_max if peak else 0.0,
                mes_pico=peak.mes_pico if peak else "",
                estado=peak.estado if peak else "sin_dato",
                distrito_pico=_title(peak.distrito) if peak else "",
                clientes=len(group),
                clientes_expuestos=len(exposed),
                saldo_expuesto=sum(c.saldo_capital for c in exposed),
                confianza=_confidence(meses),
                serie=tuple(
                    MonthPoint(
                        periodo=periodo,
                        probabilidad=max(
                            (month_probs.get((u, h), 0.0) for u in districts), default=0.0
                        ),
                    )
                    for h, periodo in periods
                ),
            )
        )
    return Monitor(
        meses=meses,
        data_until=data.data_until,
        periodo_desde=periods[0][1] if periods else "",
        periodo_hasta=periods[-1][1] if periods else "",
        agencies=tuple(result),
        alerts=_alerts(data, clients, outlooks),
    )


def _alerts(
    data: PortfolioData, clients: list[Client], outlooks: dict[str, DistrictOutlook]
) -> tuple[ClimateAlert, ...]:
    by_district: dict[str, list[Client]] = defaultdict(list)
    for c in clients:
        o = outlooks.get(c.ubigeo)
        if o and o.estado in ALERT_STATES:
            by_district[c.ubigeo].append(c)
    alerts = []
    for ubigeo, group in by_district.items():
        o = outlooks[ubigeo]
        counts: dict[str, int] = defaultdict(int)
        for c in group:
            counts[c.agencia_id] += 1
        agencia_id = max(counts, key=lambda a: counts[a])
        alerts.append(
            ClimateAlert(
                ubigeo=ubigeo,
                distrito=_title(o.distrito),
                provincia=_title(o.provincia),
                agencia_id=agencia_id,
                agencia=agency_name(data.clients, agencia_id),
                estado=o.estado,
                prob_max=o.prob_max,
                mes_pico=o.mes_pico,
                clientes=len(group),
                saldo_capital=sum(c.saldo_capital for c in group),
            )
        )
    alerts.sort(key=lambda a: (a.estado != "critico", -a.prob_max, -a.clientes))
    return tuple(alerts[:MAX_ALERTS])
