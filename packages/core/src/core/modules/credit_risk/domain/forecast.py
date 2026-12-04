"""From bucket probabilities to zones, clients and provision expense, for windows of 1..N months.

For a window of ``N`` months after the last data month ``T``:

- Climate of a district: worst monthly state of ``T + 1 .. T + N`` (crítico > alto > medio > bajo),
  its highest probability and the probability of at least one emergency.
- A credit's provision at the end of the window is expected over the buckets of ``T + N``:
  ``sum_b P(bucket b) x provision if it ended in b`` (balance and guarantees as at ``T``).
- Gasto de provisiones esperado = that expected requirement - the provision held at ``T``.
  Provisions are a stock: the expense of the window is the change, never a sum of months.
- A credit is *afectado* when, in some month of the window, it is more likely than not to be
  in a worse category than today.
"""

from collections import defaultdict
from collections.abc import Mapping

import numpy as np
from numpy.typing import NDArray

from core.modules.credit_risk.domain.climate import (
    STATE_LABELS,
    ClimateState,
    climate_state,
    window_climate,
)
from core.modules.credit_risk.domain.entities import (
    CreditForecast,
    CreditPosition,
    CurrentPortfolio,
    District,
    ProvisionForecastRun,
    WindowTotals,
    ZoneForecast,
    ZoneMonth,
)
from core.modules.credit_risk.domain.errors import InvalidWindowError
from core.modules.credit_risk.domain.features import MAX_WINDOW
from core.modules.credit_risk.domain.sbs import (
    ARREARS_BUCKETS,
    CATEGORY_LABELS,
    DEFAULT_POLICY,
    N_BUCKETS,
    ProvisionPolicy,
    RiskCategory,
    bucket_rates,
    category_for,
    category_of_bucket,
    credit_type,
    expected_days,
)
from core.modules.risk_model.domain.forecast import add_months

AFFECTED_PROBABILITY = 0.5
NO_DATA_STATE = "sin_dato"


def credit_provision_by_bucket(
    credit: CreditPosition, policy: ProvisionPolicy
) -> NDArray[np.float64]:
    rates = np.array(
        bucket_rates(
            credit_type(credit.tipo_credito),
            eligible_payroll=credit.elegible_planilla,
            pledge=credit.pignoraticio,
            policy=policy,
        ),
        dtype=np.float64,
    )
    split = np.array(
        [
            credit.sk_sin_garantia,
            credit.sk_gar_preferida,
            credit.sk_gar_muy_rapida,
            credit.sk_gar_autoliquidable,
        ],
        dtype=np.float64,
    )
    return np.asarray(rates @ split, dtype=np.float64)


def _check(current: CurrentPortfolio, probabilities: Mapping[int, NDArray[np.float64]]) -> int:
    months = len(current.rules)
    if not 1 <= months <= MAX_WINDOW:
        raise InvalidWindowError(months, MAX_WINDOW)
    expected = (len(current.credits), N_BUCKETS)
    for h in range(1, months + 1):
        if h not in probabilities or probabilities[h].shape != expected:
            raise ValueError(f"faltan probabilidades de forma {expected} para el mes {h}")
    for outlook in current.outlook:
        if len(outlook.probabilities) < months:
            raise ValueError(f"el distrito {outlook.district.ubigeo} no tiene {months} meses")
    return months


def build_forecast(
    current: CurrentPortfolio,
    probabilities: Mapping[int, NDArray[np.float64]],
    *,
    generated_at: str,
    policy: ProvisionPolicy = DEFAULT_POLICY,
) -> ProvisionForecastRun:
    """``probabilities[h][i]`` = P(bucket) of credit ``i`` at ``h`` months, for h = 1..N."""
    months = _check(current, probabilities)
    rules = current.rules[:months]
    T = current.data_until
    districts: dict[str, District] = {o.district.ubigeo: o.district for o in current.outlook}

    zone_months = tuple(
        ZoneMonth(
            ubigeo=o.district.ubigeo,
            periodo=add_months(T, rule.horizon),
            horizonte=rule.horizon,
            probabilidad=float(o.probabilities[k]),
            estado=climate_state(o.probabilities[k], rule).label,
        )
        for o in current.outlook
        for k, rule in enumerate(rules)
    )

    # per credit: provision in each bucket, today's category, P(worse than today) per month
    n = len(current.credits)
    provision = np.zeros((n, N_BUCKETS))
    worse_than_now = np.zeros((n, N_BUCKETS))
    category_table = np.zeros((n, N_BUCKETS), dtype=np.int64)
    current_category: list[RiskCategory] = []
    for i, credit in enumerate(current.credits):
        kind = credit_type(credit.tipo_credito)
        provision[i] = credit_provision_by_bucket(credit, policy)
        now = category_for(credit.dias_atraso, kind)
        current_category.append(now)
        cats = [category_of_bucket(b, kind) for b in range(N_BUCKETS)]
        category_table[i] = cats
        worse_than_now[i] = [1.0 if c > now else 0.0 for c in cats]
    p_worse = np.stack(
        [(probabilities[h] * worse_than_now).sum(axis=1) for h in range(1, months + 1)], axis=1
    )

    zones: list[ZoneForecast] = []
    credits_out: list[CreditForecast] = []
    totals: list[WindowTotals] = []
    for window in range(1, months + 1):
        until = add_months(T, window)
        since = add_months(T, 1)
        climate = {
            o.district.ubigeo: window_climate(o.probabilities[:window], rules[:window])
            for o in current.outlook
        }
        end = probabilities[window]
        expected_required = (end * provision).sum(axis=1)
        deterioration = p_worse[:, :window].max(axis=1)

        by_zone: dict[str, list[int]] = defaultdict(list)
        for i, credit in enumerate(current.credits):
            by_zone[credit.ubigeo].append(i)
            zone_climate = climate.get(credit.ubigeo)
            district = districts.get(credit.ubigeo)
            cat_proba = np.zeros(len(RiskCategory))
            np.add.at(cat_proba, category_table[i], end[i])
            credits_out.append(
                CreditForecast(
                    meses=window,
                    data_until=T,
                    periodo_hasta=until,
                    credito_id=credit.credito_id,
                    cliente_id=credit.cliente_id,
                    nombre_cliente=credit.nombre_cliente,
                    asesor_id=credit.asesor_id,
                    agencia_id=credit.agencia_id,
                    ubigeo=credit.ubigeo,
                    departamento=district.departamento if district else "",
                    provincia=district.provincia if district else "",
                    distrito=district.distrito if district else "",
                    tipo_credito=credit.tipo_credito,
                    rubro_actividad=credit.rubro_actividad,
                    estado_climatico=zone_climate.state.label if zone_climate else NO_DATA_STATE,
                    prob_clima_max=zone_climate.probability_max if zone_climate else 0.0,
                    saldo_capital=credit.saldo_capital,
                    sk_sin_garantia=credit.sk_sin_garantia,
                    sk_gar_preferida=credit.sk_gar_preferida,
                    sk_gar_muy_rapida=credit.sk_gar_muy_rapida,
                    sk_gar_autoliquidable=credit.sk_gar_autoliquidable,
                    dias_atraso_actual=credit.dias_atraso,
                    categoria_actual=current_category[i].label,
                    tramo_probable=ARREARS_BUCKETS[int(end[i].argmax())].label,
                    dias_atraso_esperados=expected_days(end[i].tolist()),
                    categoria_esperada=CATEGORY_LABELS[RiskCategory(int(cat_proba.argmax()))],
                    prob_deterioro=float(deterioration[i]),
                    afectado=bool(deterioration[i] >= AFFECTED_PROBABILITY),
                    provision_constituida=credit.provision_constituida,
                    provision_requerida_esperada=float(expected_required[i]),
                    gasto_provisiones_esperado=float(
                        expected_required[i] - credit.provision_constituida
                    ),
                    prob_tramos=tuple(float(p) for p in end[i]),
                )
            )

        window_zones: list[ZoneForecast] = []
        for o in current.outlook:
            u = o.district.ubigeo
            idx = by_zone.get(u, [])
            c = climate[u]
            chosen = [current.credits[i] for i in idx]
            window_zones.append(
                ZoneForecast(
                    meses=window,
                    data_until=T,
                    periodo_desde=since,
                    periodo_hasta=until,
                    ubigeo=u,
                    departamento=o.district.departamento,
                    provincia=o.district.provincia,
                    distrito=o.district.distrito,
                    latitud=o.district.latitud,
                    longitud=o.district.longitud,
                    prob_max=c.probability_max,
                    prob_alguna=c.probability_any,
                    mes_pico=add_months(T, c.peak_horizon),
                    estado=c.state.label,
                    meses_alerta=c.alert_months,
                    clientes=len({cr.cliente_id for cr in chosen}),
                    creditos=len(chosen),
                    clientes_afectados=len(
                        {
                            current.credits[i].cliente_id
                            for i in idx
                            if deterioration[i] >= AFFECTED_PROBABILITY
                        }
                    ),
                    saldo_capital=float(sum(cr.saldo_capital for cr in chosen)),
                    provision_constituida=float(sum(cr.provision_constituida for cr in chosen)),
                    provision_requerida_esperada=float(expected_required[idx].sum()),
                    gasto_provisiones_esperado=float(
                        expected_required[idx].sum()
                        - sum(cr.provision_constituida for cr in chosen)
                    ),
                )
            )
        zones.extend(window_zones)
        totals.append(
            _totals(
                window,
                since,
                until,
                window_zones,
                current.credits,
                deterioration,
                expected_required,
            )
        )

    return ProvisionForecastRun(
        data_until=T,
        generated_at=generated_at,
        max_months=months,
        zone_months=zone_months,
        zones=tuple(zones),
        credits=tuple(credits_out),
        totals=tuple(totals),
    )


def _totals(
    window: int,
    since: str,
    until: str,
    zones: list[ZoneForecast],
    credits: tuple[CreditPosition, ...],
    deterioration: NDArray[np.float64],
    expected_required: NDArray[np.float64],
) -> WindowTotals:
    by_state = {STATE_LABELS[s]: 0 for s in reversed(ClimateState)}
    expense_by_state = {STATE_LABELS[s]: 0.0 for s in reversed(ClimateState)}
    for z in zones:
        by_state[z.estado] += 1
        expense_by_state[z.estado] += z.gasto_provisiones_esperado
    constituted = float(sum(c.provision_constituida for c in credits))
    return WindowTotals(
        meses=window,
        periodo_desde=since,
        periodo_hasta=until,
        zonas_por_estado=by_state,
        clientes=len({c.cliente_id for c in credits}),
        clientes_afectados=len(
            {
                c.cliente_id
                for c, d in zip(credits, deterioration, strict=True)
                if d >= AFFECTED_PROBABILITY
            }
        ),
        creditos=len(credits),
        saldo_capital=float(sum(c.saldo_capital for c in credits)),
        provision_constituida=constituted,
        provision_requerida_esperada=float(expected_required.sum()),
        gasto_provisiones_esperado=float(expected_required.sum()) - constituted,
        gasto_por_estado=expense_by_state,
    )
