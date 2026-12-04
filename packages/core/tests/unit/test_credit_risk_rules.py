"""SBS tables, climate states, window forecast and metrics (pure domain)."""

import math
from itertools import product

import numpy as np
import pytest

from core.modules.credit_risk import (
    ARREARS_BUCKETS,
    ArrearsSplit,
    ClimateState,
    CreditPosition,
    CreditTerms,
    CreditType,
    CurrentPortfolio,
    District,
    DistrictOutlook,
    HorizonRule,
    InvalidWindowError,
    ProvisionPolicy,
    RiskCategory,
    build_forecast,
    category_for,
    climate_state,
    expected_provision,
    provision_expense,
    required_provision,
    split_balance,
    window_climate,
)
from core.modules.credit_risk.domain.climate import probability_any
from core.modules.credit_risk.domain.features import over_indebted
from core.modules.credit_risk.domain.metrics import TransitionBaseline, arrears_metrics, roc_auc
from core.modules.credit_risk.domain.sbs import (
    InvalidArrearsError,
    UnknownCreditTypeError,
    bucket_of,
    category_of_bucket,
    category_probabilities,
    component_rates,
    credit_type,
    expected_days,
    provision_by_bucket,
)

C = CreditType
R = RiskCategory

# --- classification table ---------------------------------------------------------------


@pytest.mark.parametrize(
    ("days", "expected"),
    [
        (0, R.NORMAL),
        (8, R.NORMAL),
        (9, R.CPP),
        (30, R.CPP),
        (31, R.DEFICIENTE),
        (60, R.DEFICIENTE),
        (61, R.DUDOSO),
        (120, R.DUDOSO),
        (121, R.PERDIDA),
        (900, R.PERDIDA),
    ],
)
@pytest.mark.parametrize(
    "kind", [C.MICROEMPRESA, C.PEQUENA_EMPRESA, C.CONSUMO_REVOLVENTE, C.CONSUMO_NO_REVOLVENTE]
)
def test_small_business_and_consumer_categories(days: int, expected: R, kind: C) -> None:
    assert category_for(days, kind) is expected


@pytest.mark.parametrize(
    ("days", "expected"),
    [
        (0, R.NORMAL),
        (30, R.NORMAL),
        (31, R.CPP),
        (60, R.CPP),
        (61, R.DEFICIENTE),
        (120, R.DEFICIENTE),
        (121, R.DUDOSO),
        (365, R.DUDOSO),
        (366, R.PERDIDA),
    ],
)
def test_mortgage_categories(days: int, expected: R) -> None:
    assert category_for(days, C.HIPOTECARIO) is expected


@pytest.mark.parametrize(
    ("days", "expected"),
    [
        (0, R.NORMAL),
        (1, R.CPP),
        (60, R.CPP),
        (61, R.DEFICIENTE),
        (120, R.DEFICIENTE),
        (121, R.DUDOSO),
        (365, R.DUDOSO),
        (366, R.PERDIDA),
    ],
)
@pytest.mark.parametrize("kind", [C.CORPORATIVO, C.GRANDE_EMPRESA, C.MEDIANA_EMPRESA])
def test_wholesale_categories_by_days(days: int, expected: R, kind: C) -> None:
    assert category_for(days, kind) is expected


def test_buckets_contain_every_cut_of_the_table() -> None:
    assert [b.label for b in ARREARS_BUCKETS] == [
        "0",
        "1-8",
        "9-30",
        "31-60",
        "61-120",
        "121-365",
        ">365",
    ]
    # every day maps to one bucket, and the bucket gives the same category as the days
    for days, kind in product(range(0, 500), CreditType):
        assert category_of_bucket(bucket_of(days), kind) is category_for(days, kind)
    with pytest.raises(InvalidArrearsError):
        bucket_of(-1)
    with pytest.raises(UnknownCreditTypeError):
        credit_type("leasing")


# --- provision table --------------------------------------------------------------------


def _terms(kind: C, sk: float = 10_000.0, **cover: float) -> CreditTerms:
    return CreditTerms(kind, split_balance(sk, **cover))


@pytest.mark.parametrize(
    ("kind", "rate"),
    [
        (C.CORPORATIVO, 0.011),
        (C.GRANDE_EMPRESA, 0.0115),
        (C.MEDIANA_EMPRESA, 0.013),
        (C.PEQUENA_EMPRESA, 0.015),
        (C.MICROEMPRESA, 0.015),
        (C.CONSUMO_REVOLVENTE, 0.025),
        (C.CONSUMO_NO_REVOLVENTE, 0.02),
        (C.HIPOTECARIO, 0.011),
    ],
)
def test_normal_rate_is_fixed_plus_procyclical(kind: C, rate: float) -> None:
    assert required_provision(R.NORMAL, _terms(kind)) == pytest.approx(10_000 * rate)


def test_procyclical_can_be_turned_off_and_payroll_credits_use_point_three() -> None:
    off = ProvisionPolicy(procyclical=False)
    assert required_provision(R.NORMAL, _terms(C.MICROEMPRESA), off) == pytest.approx(100.0)
    payroll = CreditTerms(C.CONSUMO_NO_REVOLVENTE, split_balance(10_000), eligible_payroll=True)
    assert required_provision(R.NORMAL, payroll) == pytest.approx(130.0)  # 1.00% + 0.30%


@pytest.mark.parametrize(
    ("category", "rates"),
    [
        (R.CPP, (0.05, 0.025, 0.0125, 0.01)),
        (R.DEFICIENTE, (0.25, 0.125, 0.0625, 0.01)),
        (R.DUDOSO, (0.60, 0.30, 0.15, 0.01)),
        (R.PERDIDA, (1.0, 0.60, 0.30, 0.01)),
    ],
)
def test_specific_tables_one_to_four(category: R, rates: tuple[float, ...]) -> None:
    t1, t2, t3, t4 = rates
    terms = _terms(
        C.PEQUENA_EMPRESA,
        10_000,
        preferida=3_000,
        muy_rapida_realizacion=2_000,
        autoliquidable=1_000,
    )
    assert terms.split.total == pytest.approx(10_000)
    expected = 4_000 * t1 + 3_000 * t2 + 2_000 * t3 + 1_000 * t4
    assert required_provision(category, terms) == pytest.approx(expected)


def test_worked_example_from_the_tables() -> None:
    """Micro, Deficiente (45 days), SK 10,000: 1,000 self-liquidating deposit, 4,000 mortgage,
    5,000 without guarantee -> 5,000 x 25% + 4,000 x 12.5% + 1,000 x 1% = 1,760."""
    terms = _terms(C.MICROEMPRESA, 10_000, preferida=4_000, autoliquidable=1_000)
    assert category_for(45, C.MICROEMPRESA) is R.DEFICIENTE
    required = required_provision(category_for(45, C.MICROEMPRESA), terms)
    assert required == pytest.approx(1_760.0)
    # it held the Normal provision (1.5%) last month: the expense is the difference
    assert provision_expense(required, 150.0) == pytest.approx(1_610.0)
    assert provision_expense(100.0, 150.0) == pytest.approx(-50.0)  # release


def test_split_covers_with_the_most_liquid_guarantee_first() -> None:
    split = split_balance(5_000, preferida=10_000, muy_rapida_realizacion=1_000, autoliquidable=500)
    assert (split.autoliquidable, split.muy_rapida_realizacion, split.preferida) == (
        500,
        1_000,
        3_500,
    )
    assert split.sin_garantia == 0
    assert split_balance(5_000).sin_garantia == 5_000
    with pytest.raises(ValueError):
        split_balance(-1)


def test_consumer_guarantees_only_count_where_the_table_allows() -> None:
    # Table 2 only for pledged revolving consumer credit; Table 3 only for payroll credits
    plain = CreditTerms(
        C.CONSUMO_NO_REVOLVENTE, split_balance(10_000, muy_rapida_realizacion=10_000)
    )
    payroll = CreditTerms(
        C.CONSUMO_NO_REVOLVENTE,
        split_balance(10_000, muy_rapida_realizacion=10_000),
        eligible_payroll=True,
    )
    assert required_provision(R.DUDOSO, plain) == pytest.approx(6_000)  # treated as Table 1
    assert required_provision(R.DUDOSO, payroll) == pytest.approx(1_500)  # Table 3: 15%
    jewels = split_balance(1_000, preferida=1_000)
    pledged = CreditTerms(C.CONSUMO_REVOLVENTE, jewels, pledge=True)
    card = CreditTerms(C.CONSUMO_REVOLVENTE, jewels)
    assert required_provision(R.PERDIDA, pledged) == pytest.approx(600)
    assert required_provision(R.PERDIDA, card) == pytest.approx(1_000)


def test_component_rates_match_the_scalar_rule_for_every_case() -> None:
    split = split_balance(10_000, preferida=2_500, muy_rapida_realizacion=1_500, autoliquidable=700)
    parts = (
        split.sin_garantia,
        split.preferida,
        split.muy_rapida_realizacion,
        split.autoliquidable,
    )
    for kind, category, eligible, pledge, procyclical in product(
        CreditType, RiskCategory, (False, True), (False, True), (False, True)
    ):
        policy = ProvisionPolicy(procyclical)
        rates = component_rates(
            category, kind, eligible_payroll=eligible, pledge=pledge, policy=policy
        )
        terms = CreditTerms(kind, split, eligible, pledge)
        assert sum(p * r for p, r in zip(parts, rates, strict=True)) == pytest.approx(
            required_provision(category, terms, policy)
        )


def test_expected_provision_weights_each_bucket() -> None:
    terms = _terms(C.MICROEMPRESA, 10_000)
    by_bucket = provision_by_bucket(terms)
    assert by_bucket == pytest.approx((150, 150, 500, 2_500, 6_000, 10_000, 10_000))
    certain = [0, 0, 0, 1, 0, 0, 0]
    assert expected_provision(certain, terms) == pytest.approx(2_500)
    mix = [0.5, 0, 0, 0.5, 0, 0, 0]
    assert expected_provision(mix, terms) == pytest.approx(0.5 * 150 + 0.5 * 2_500)
    assert category_probabilities(mix, C.MICROEMPRESA) == (0.5, 0.0, 0.5, 0.0, 0.0)
    assert expected_days([1, 0, 0, 0, 0, 0, 0]) == 0
    with pytest.raises(ValueError):
        expected_provision([1.0], terms)


def test_over_indebtedness_flag() -> None:
    assert over_indebted(0.55, 1, 0)
    assert over_indebted(0.30, 4, 2)
    assert not over_indebted(0.30, 4, 1)
    assert not over_indebted(0.50, 2, 3)


# --- climate ----------------------------------------------------------------------------

RULE = HorizonRule(1, alert_threshold=0.40, base_rate=0.17)


def test_climate_states() -> None:
    assert climate_state(0.75, RULE) is ClimateState.CRITICO
    assert climate_state(0.70, RULE) is ClimateState.CRITICO
    assert climate_state(0.45, RULE) is ClimateState.ALTO
    assert climate_state(0.20, RULE) is ClimateState.MEDIO
    assert climate_state(0.05, RULE) is ClimateState.BAJO
    assert ClimateState.CRITICO.label == "critico"
    with pytest.raises(ValueError):
        climate_state(math.nan, RULE)


def test_window_takes_the_worst_month() -> None:
    rules = [HorizonRule(h, 0.40, 0.17) for h in (1, 2, 3)]
    w = window_climate([0.10, 0.50, 0.20], rules)
    assert w.state is ClimateState.ALTO
    assert (w.probability_max, w.peak_horizon, w.alert_months) == (0.50, 2, 1)
    assert w.probability_any == pytest.approx(1 - 0.9 * 0.5 * 0.8)
    assert window_climate([0.10], rules[:1]).state is ClimateState.BAJO
    assert probability_any([]) == 0.0
    with pytest.raises(ValueError):
        window_climate([0.1, 0.2], rules)


# --- window forecast --------------------------------------------------------------------


def _credit(
    cid: str, client: str, ubigeo: str, days: int = 0, sk: float = 10_000.0
) -> CreditPosition:
    return CreditPosition(
        credito_id=cid,
        cliente_id=client,
        nombre_cliente=f"Cliente {client}",
        asesor_id="AS-1",
        agencia_id="AG-1",
        ubigeo=ubigeo,
        tipo_credito="microempresa",
        rubro_actividad="cultivo de arroz",
        saldo_capital=sk,
        sk_sin_garantia=sk,
        sk_gar_preferida=0.0,
        sk_gar_muy_rapida=0.0,
        sk_gar_autoliquidable=0.0,
        elegible_planilla=False,
        pignoraticio=False,
        dias_atraso=days,
        provision_constituida=sk * 0.015 if days <= 8 else sk * 0.05,
    )


def _current(months: int = 2) -> CurrentPortfolio:
    districts = [
        District("130101", "LA LIBERTAD", "TRUJILLO", "TRUJILLO", -8.1, -79.0),
        District("200101", "PIURA", "PIURA", "PIURA", -5.2, -80.6),
        District("010101", "AMAZONAS", "CHACHAPOYAS", "CHACHAPOYAS", -6.2, -77.9),
    ]
    probs = {"130101": (0.80, 0.30), "200101": (0.10, 0.45), "010101": (0.05, 0.05)}
    return CurrentPortfolio(
        data_until="2025-12",
        credits=(
            _credit("CR1", "CL1", "130101"),
            _credit("CR2", "CL1", "130101", days=15),
            _credit("CR3", "CL2", "200101"),
        ),
        features={h: np.zeros((3, 2)) for h in range(1, months + 1)},
        outlook=tuple(DistrictOutlook(d, probs[d.ubigeo][:months]) for d in districts),
        rules=tuple(HorizonRule(h, 0.40, 0.17) for h in range(1, months + 1)),
    )


def test_build_forecast_zones_clients_and_expense() -> None:
    stay = np.array([1.0, 0, 0, 0, 0, 0, 0])
    to_deficiente = np.array([0, 0, 0, 1.0, 0, 0, 0])
    half = np.array([0.5, 0, 0, 0.5, 0, 0, 0])
    probabilities = {
        1: np.stack([half, to_deficiente, stay]),
        2: np.stack([stay, to_deficiente, stay]),
    }
    run = build_forecast(_current(), probabilities, generated_at="2026-01-01T00:00:00")
    assert run.max_months == 2
    assert len(run.zone_months) == 3 * 2
    assert {(m.ubigeo, m.periodo, m.estado) for m in run.zone_months if m.horizonte == 1} == {
        ("130101", "2026-01", "critico"),
        ("200101", "2026-01", "bajo"),
        ("010101", "2026-01", "bajo"),
    }

    one = {z.ubigeo: z for z in run.zones if z.meses == 1}
    two = {z.ubigeo: z for z in run.zones if z.meses == 2}
    assert one["130101"].estado == "critico" and two["200101"].estado == "alto"
    assert one["200101"].estado == "bajo"
    assert (two["200101"].mes_pico, two["200101"].prob_max) == ("2026-02", 0.45)
    assert (one["130101"].clientes, one["130101"].creditos) == (1, 2)
    assert one["010101"].creditos == 0 and one["010101"].gasto_provisiones_esperado == 0

    # window 1: CR1 half Normal (150) / half Deficiente (2,500); CR2 Deficiente; CR3 Normal
    credits1 = {c.credito_id: c for c in run.credits if c.meses == 1}
    assert credits1["CR1"].provision_requerida_esperada == pytest.approx(0.5 * 150 + 0.5 * 2_500)
    assert credits1["CR1"].gasto_provisiones_esperado == pytest.approx(1_325 - 150)
    assert credits1["CR1"].afectado and credits1["CR1"].prob_deterioro == pytest.approx(0.5)
    assert credits1["CR2"].categoria_actual == "CPP"
    assert credits1["CR2"].categoria_esperada == "Deficiente"
    assert credits1["CR2"].gasto_provisiones_esperado == pytest.approx(2_500 - 500)
    assert credits1["CR3"].gasto_provisiones_esperado == pytest.approx(0)
    assert not credits1["CR3"].afectado
    assert credits1["CR3"].estado_climatico == "bajo"

    # window 2: the expense uses month 2 only (stock, not a sum), deterioration the worst month
    credits2 = {c.credito_id: c for c in run.credits if c.meses == 2}
    assert credits2["CR1"].gasto_provisiones_esperado == pytest.approx(0)
    assert credits2["CR1"].prob_deterioro == pytest.approx(0.5)

    total1 = run.totals_for(1)
    assert total1.zonas_por_estado == {"critico": 1, "alto": 0, "medio": 0, "bajo": 2}
    assert total1.clientes == 2 and total1.clientes_afectados == 1
    assert total1.gasto_provisiones_esperado == pytest.approx(
        sum(c.gasto_provisiones_esperado for c in credits1.values())
    )
    assert total1.gasto_provisiones_esperado == pytest.approx(
        sum(z.gasto_provisiones_esperado for z in one.values())
    )
    assert total1.gasto_por_estado["critico"] == pytest.approx(
        one["130101"].gasto_provisiones_esperado
    )


def test_build_forecast_validates_shapes() -> None:
    with pytest.raises(ValueError):
        build_forecast(_current(), {1: np.zeros((3, 7))}, generated_at="x")
    empty = CurrentPortfolio("2025-12", (), {}, (), ())
    with pytest.raises(InvalidWindowError):
        build_forecast(empty, {}, generated_at="x")


# --- metrics ----------------------------------------------------------------------------


def _split(y: list[int], current: list[int], h: list[int]) -> ArrearsSplit:
    n = len(y)
    return ArrearsSplit(
        x=np.zeros((n, 1)),
        y=np.array(y),
        horizon=np.array(h),
        current_bucket=np.array(current),
        issue_period=("2025-01",) * n,
        ubigeo=("130101",) * n,
        credit_type=("microempresa",) * n,
        rubro=("bodega",) * n,
        provision_by_bucket=np.tile([150, 150, 500, 2500, 6000, 10000, 10000], (n, 1)).astype(
            float
        ),
        realized_provision=np.array(
            [[150, 150, 500, 2500, 6000, 10000, 10000][v] for v in y], dtype=float
        ),
        constituted=np.full(n, 150.0),
    )


def test_roc_auc_handles_ties() -> None:
    assert roc_auc(np.array([0, 0, 1, 1]), np.array([0.1, 0.4, 0.35, 0.8])) == pytest.approx(0.75)
    assert roc_auc(np.array([0, 1]), np.array([0.5, 0.5])) == pytest.approx(0.5)
    assert math.isnan(roc_auc(np.array([1, 1]), np.array([0.1, 0.2])))


def test_metrics_and_transition_baseline() -> None:
    split = _split(y=[0, 3, 0, 2], current=[0, 0, 0, 2], h=[1, 1, 2, 1])
    perfect = np.eye(7)[split.y]
    m = arrears_metrics(split, perfect)
    assert m.log_loss == pytest.approx(0, abs=1e-9)
    assert (m.bucket_accuracy, m.category_accuracy) == (1.0, 1.0)
    assert m.deterioration_rate == pytest.approx(1 / 3)
    assert m.deterioration_recall == 1.0 and m.deterioration_auc == 1.0
    assert m.expected_provision == pytest.approx(m.realized_provision)
    assert m.provision_error_pct == pytest.approx(0)

    baseline = TransitionBaseline(split).predict_proba(split)
    assert baseline.shape == (4, 7)
    assert np.allclose(baseline.sum(axis=1), 1.0)
    # from bucket 0 at h=1, bucket 3 happened once and bucket 0 once (plus smoothing)
    assert baseline[0, 0] == pytest.approx(baseline[0, 3])
    assert baseline[0, 0] > baseline[0, 1]
    with pytest.raises(ValueError):
        arrears_metrics(split, np.zeros((4, 3)))
