"""SBS rules (Res. SBS 11356-2008): days past due -> risk category -> required provision.

Two tables drive everything:

- Table "clasificación": days past due and credit type give the debtor category.
- Table "provisiones": a Normal credit takes the generic rate of its credit type (fixed plus
  procyclical); a credit above Normal takes the specific rate of its category for each part of
  the balance, depending on the guarantee that covers that part (Tables 1 to 4).

The model predicts an *arrears bucket*; the buckets below contain every cut of the
classification table, so a bucket maps to exactly one category for every credit type.

Pure Python: no I/O, no numeric libraries.
"""

from collections.abc import Sequence
from dataclasses import dataclass
from enum import IntEnum, StrEnum

from core.modules.credit_risk.domain.errors import CreditRiskError


class CreditType(StrEnum):
    CORPORATIVO = "corporativo"
    GRANDE_EMPRESA = "grande_empresa"
    MEDIANA_EMPRESA = "mediana_empresa"
    PEQUENA_EMPRESA = "pequena_empresa"
    MICROEMPRESA = "microempresa"
    CONSUMO_REVOLVENTE = "consumo_revolvente"
    CONSUMO_NO_REVOLVENTE = "consumo_no_revolvente"
    HIPOTECARIO = "hipotecario"


class RiskCategory(IntEnum):
    """Ordered from best to worst, so ``max`` gives the worst category."""

    NORMAL = 0
    CPP = 1
    DEFICIENTE = 2
    DUDOSO = 3
    PERDIDA = 4

    @property
    def label(self) -> str:
        return CATEGORY_LABELS[self]


CATEGORY_LABELS: dict[RiskCategory, str] = {
    RiskCategory.NORMAL: "Normal",
    RiskCategory.CPP: "CPP",
    RiskCategory.DEFICIENTE: "Deficiente",
    RiskCategory.DUDOSO: "Dudoso",
    RiskCategory.PERDIDA: "Pérdida",
}


@dataclass(frozen=True, slots=True)
class ArrearsBucket:
    index: int
    label: str
    low: int
    high: int | None  # None = no upper limit

    def contains(self, days: int) -> bool:
        return days >= self.low and (self.high is None or days <= self.high)

    @property
    def representative_days(self) -> float:
        """A typical number of days inside the bucket (for an expected-days summary)."""
        if self.high is None:
            return float(self.low + 180)
        return (self.low + self.high) / 2


# Union of every cut of the classification table (8 / 30 / 60 / 120 / 365 days).
ARREARS_BUCKETS: tuple[ArrearsBucket, ...] = (
    ArrearsBucket(0, "0", 0, 0),
    ArrearsBucket(1, "1-8", 1, 8),
    ArrearsBucket(2, "9-30", 9, 30),
    ArrearsBucket(3, "31-60", 31, 60),
    ArrearsBucket(4, "61-120", 61, 120),
    ArrearsBucket(5, "121-365", 121, 365),
    ArrearsBucket(6, ">365", 366, None),
)
N_BUCKETS = len(ARREARS_BUCKETS)

# Category of each bucket, per group of credit types.
_RETAIL = (
    RiskCategory.NORMAL,  # 0
    RiskCategory.NORMAL,  # 1-8
    RiskCategory.CPP,  # 9-30
    RiskCategory.DEFICIENTE,  # 31-60
    RiskCategory.DUDOSO,  # 61-120
    RiskCategory.PERDIDA,  # 121-365
    RiskCategory.PERDIDA,  # >365
)
_MORTGAGE = (
    RiskCategory.NORMAL,
    RiskCategory.NORMAL,
    RiskCategory.NORMAL,  # 9-30
    RiskCategory.CPP,  # 31-60
    RiskCategory.DEFICIENTE,  # 61-120
    RiskCategory.DUDOSO,  # 121-365
    RiskCategory.PERDIDA,  # >365
)
# Corporate, large and medium companies: "puntual" is Normal; the financial analysis is not
# modelled, so days alone decide (up to 60 CPP, 61-120 Deficiente, 121-365 Dudoso).
_WHOLESALE = (
    RiskCategory.NORMAL,
    RiskCategory.CPP,
    RiskCategory.CPP,
    RiskCategory.CPP,
    RiskCategory.DEFICIENTE,
    RiskCategory.DUDOSO,
    RiskCategory.PERDIDA,
)
BUCKET_CATEGORY: dict[CreditType, tuple[RiskCategory, ...]] = {
    CreditType.CORPORATIVO: _WHOLESALE,
    CreditType.GRANDE_EMPRESA: _WHOLESALE,
    CreditType.MEDIANA_EMPRESA: _WHOLESALE,
    CreditType.PEQUENA_EMPRESA: _RETAIL,
    CreditType.MICROEMPRESA: _RETAIL,
    CreditType.CONSUMO_REVOLVENTE: _RETAIL,
    CreditType.CONSUMO_NO_REVOLVENTE: _RETAIL,
    CreditType.HIPOTECARIO: _MORTGAGE,
}

# Normal category: (fixed rate, procyclical rate).
NORMAL_RATES: dict[CreditType, tuple[float, float]] = {
    CreditType.CORPORATIVO: (0.0070, 0.0040),
    CreditType.GRANDE_EMPRESA: (0.0070, 0.0045),
    CreditType.MEDIANA_EMPRESA: (0.0100, 0.0030),
    CreditType.PEQUENA_EMPRESA: (0.0100, 0.0050),
    CreditType.MICROEMPRESA: (0.0100, 0.0050),
    CreditType.CONSUMO_REVOLVENTE: (0.0100, 0.0150),
    CreditType.CONSUMO_NO_REVOLVENTE: (0.0100, 0.0100),
    CreditType.HIPOTECARIO: (0.0070, 0.0040),
}
# Footnote of the table: eligible (payroll) non-revolving consumer credits.
ELIGIBLE_PAYROLL_PROCYCLICAL = 0.0030

# Above Normal: (Table 1 sin garantías, Table 2 preferidas, Table 3 muy rápida realización,
# Table 4 preferidas autoliquidables).
SPECIFIC_RATES: dict[RiskCategory, tuple[float, float, float, float]] = {
    RiskCategory.CPP: (0.05, 0.025, 0.0125, 0.01),
    RiskCategory.DEFICIENTE: (0.25, 0.125, 0.0625, 0.01),
    RiskCategory.DUDOSO: (0.60, 0.30, 0.15, 0.01),
    RiskCategory.PERDIDA: (1.00, 0.60, 0.30, 0.01),
}

CONSUMER_TYPES = frozenset({CreditType.CONSUMO_REVOLVENTE, CreditType.CONSUMO_NO_REVOLVENTE})


class UnknownCreditTypeError(CreditRiskError, ValueError):
    def __init__(self, value: str) -> None:
        super().__init__(
            f"tipo de crédito desconocido: {value!r} (válidos: {[t.value for t in CreditType]})"
        )


class InvalidArrearsError(CreditRiskError, ValueError):
    def __init__(self, days: float) -> None:
        super().__init__(f"días de atraso inválidos: {days!r}")


def credit_type(value: str) -> CreditType:
    try:
        return CreditType(value)
    except ValueError as exc:
        raise UnknownCreditTypeError(value) from exc


def bucket_of(days: int) -> int:
    if days < 0:
        raise InvalidArrearsError(days)
    for bucket in ARREARS_BUCKETS:
        if bucket.contains(days):
            return bucket.index
    raise InvalidArrearsError(days)  # pragma: no cover - the last bucket has no upper limit


def category_of_bucket(bucket: int, kind: CreditType) -> RiskCategory:
    if not 0 <= bucket < N_BUCKETS:
        raise ValueError(f"tramo fuera de rango: {bucket}")
    return BUCKET_CATEGORY[kind][bucket]


def category_for(days: int, kind: CreditType) -> RiskCategory:
    """Classification table: days past due + credit type -> category."""
    return category_of_bucket(bucket_of(days), kind)


@dataclass(frozen=True, slots=True)
class GuaranteeSplit:
    """The capital balance (SK) split by the guarantee that covers each part. Sums to SK."""

    sin_garantia: float
    preferida: float
    muy_rapida_realizacion: float
    autoliquidable: float

    @property
    def total(self) -> float:
        return (
            self.sin_garantia + self.preferida + self.muy_rapida_realizacion + self.autoliquidable
        )


def split_balance(
    balance: float,
    *,
    preferida: float = 0.0,
    muy_rapida_realizacion: float = 0.0,
    autoliquidable: float = 0.0,
) -> GuaranteeSplit:
    """Covers the balance with the most liquid guarantee first; the rest is unguaranteed.

    The guarantee arguments are the amounts each guarantee can cover (its recognised value).
    """
    if balance < 0 or min(preferida, muy_rapida_realizacion, autoliquidable) < 0:
        raise ValueError("el saldo y las garantías no pueden ser negativos")
    left = balance
    auto = min(left, autoliquidable)
    left -= auto
    fast = min(left, muy_rapida_realizacion)
    left -= fast
    pref = min(left, preferida)
    left -= pref
    return GuaranteeSplit(
        sin_garantia=left, preferida=pref, muy_rapida_realizacion=fast, autoliquidable=auto
    )


@dataclass(frozen=True, slots=True)
class ProvisionPolicy:
    """``procyclical`` adds the procyclical component to the Normal rate (the SBS turns it
    on and off; the table shows it on)."""

    procyclical: bool = True


DEFAULT_POLICY = ProvisionPolicy()


@dataclass(frozen=True, slots=True)
class CreditTerms:
    """What the provision of a credit depends on, besides its category."""

    kind: CreditType
    split: GuaranteeSplit
    eligible_payroll: bool = False  # consumo no revolvente por convenio de planilla
    pledge: bool = False  # consumo revolvente pignoraticio


def normal_rate(terms: CreditTerms, policy: ProvisionPolicy) -> float:
    fixed, procyclical = NORMAL_RATES[terms.kind]
    if terms.kind is CreditType.CONSUMO_NO_REVOLVENTE and terms.eligible_payroll:
        procyclical = ELIGIBLE_PAYROLL_PROCYCLICAL
    return fixed + (procyclical if policy.procyclical else 0.0)


def recognised_split(terms: CreditTerms) -> GuaranteeSplit:
    """Consumer credits only use Table 2 when pledged (revolving) and Table 3 when payroll
    eligible (non-revolving); otherwise those parts are provisioned as unguaranteed."""
    split = terms.split
    if terms.kind not in CONSUMER_TYPES:
        return split
    use_preferred = terms.kind is CreditType.CONSUMO_REVOLVENTE and terms.pledge
    use_fast = terms.kind is CreditType.CONSUMO_NO_REVOLVENTE and terms.eligible_payroll
    preferred = split.preferida if use_preferred else 0.0
    fast = split.muy_rapida_realizacion if use_fast else 0.0
    return GuaranteeSplit(
        sin_garantia=split.sin_garantia
        + (split.preferida - preferred)
        + (split.muy_rapida_realizacion - fast),
        preferida=preferred,
        muy_rapida_realizacion=fast,
        autoliquidable=split.autoliquidable,
    )


def required_provision(
    category: RiskCategory, terms: CreditTerms, policy: ProvisionPolicy = DEFAULT_POLICY
) -> float:
    """Provisión requerida of one credit in one category."""
    if category is RiskCategory.NORMAL:
        return terms.split.total * normal_rate(terms, policy)
    t1, t2, t3, t4 = SPECIFIC_RATES[category]
    split = recognised_split(terms)
    return (
        split.sin_garantia * t1
        + split.preferida * t2
        + split.muy_rapida_realizacion * t3
        + split.autoliquidable * t4
    )


def required_provision_for_days(
    days: int, terms: CreditTerms, policy: ProvisionPolicy = DEFAULT_POLICY
) -> float:
    return required_provision(category_for(days, terms.kind), terms, policy)


Rates = tuple[float, float, float, float]


def component_rates(
    category: RiskCategory,
    kind: CreditType,
    *,
    eligible_payroll: bool = False,
    pledge: bool = False,
    policy: ProvisionPolicy = DEFAULT_POLICY,
) -> Rates:
    """Rate applied to each part of the balance (sin garantía, preferida, muy rápida
    realización, autoliquidable), so ``provision = sum(part x rate)``.

    Same result as ``required_provision``; this form lets a caller provision many balances
    at once with a dot product.
    """
    if category is RiskCategory.NORMAL:
        unit = split_balance(1.0)
        rate = normal_rate(CreditTerms(kind, unit, eligible_payroll, pledge), policy)
        return (rate, rate, rate, rate)
    t1, t2, t3, t4 = SPECIFIC_RATES[category]
    if kind in CONSUMER_TYPES:
        if not (kind is CreditType.CONSUMO_REVOLVENTE and pledge):
            t2 = t1
        if not (kind is CreditType.CONSUMO_NO_REVOLVENTE and eligible_payroll):
            t3 = t1
    return (t1, t2, t3, t4)


def bucket_rates(
    kind: CreditType,
    *,
    eligible_payroll: bool = False,
    pledge: bool = False,
    policy: ProvisionPolicy = DEFAULT_POLICY,
) -> tuple[Rates, ...]:
    """``component_rates`` for the category of every arrears bucket (7 rows x 4 parts)."""
    return tuple(
        component_rates(
            category_of_bucket(b.index, kind),
            kind,
            eligible_payroll=eligible_payroll,
            pledge=pledge,
            policy=policy,
        )
        for b in ARREARS_BUCKETS
    )


def provision_by_bucket(
    terms: CreditTerms, policy: ProvisionPolicy = DEFAULT_POLICY
) -> tuple[float, ...]:
    """Required provision if the credit ended in each arrears bucket."""
    return tuple(
        required_provision(category_of_bucket(b.index, terms.kind), terms, policy)
        for b in ARREARS_BUCKETS
    )


def expected_provision(
    bucket_probabilities: Sequence[float],
    terms: CreditTerms,
    policy: ProvisionPolicy = DEFAULT_POLICY,
) -> float:
    """Sum over buckets of P(bucket) x the provision that bucket would require."""
    if len(bucket_probabilities) != N_BUCKETS:
        raise ValueError(f"se esperaban {N_BUCKETS} probabilidades")
    return sum(
        p * provision
        for p, provision in zip(
            bucket_probabilities, provision_by_bucket(terms, policy), strict=True
        )
    )


def provision_expense(required: float, constituted: float) -> float:
    """Gasto de provisiones: positive = new expense; negative = release (reversión)."""
    return required - constituted


def category_probabilities(
    bucket_probabilities: Sequence[float], kind: CreditType
) -> tuple[float, ...]:
    """P(category) from P(bucket), indexed by ``RiskCategory``."""
    out = [0.0] * len(RiskCategory)
    for bucket, p in zip(ARREARS_BUCKETS, bucket_probabilities, strict=True):
        out[category_of_bucket(bucket.index, kind)] += p
    return tuple(out)


def expected_days(bucket_probabilities: Sequence[float]) -> float:
    return sum(
        p * b.representative_days
        for p, b in zip(bucket_probabilities, ARREARS_BUCKETS, strict=True)
    )
