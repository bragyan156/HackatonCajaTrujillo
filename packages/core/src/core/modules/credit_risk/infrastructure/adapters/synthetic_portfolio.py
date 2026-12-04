"""Synthetic credit portfolio driven by the real rain-emergency history of each district.

No real client data is used. The generator simulates, month by month, clients of a regional
microfinance institution (mostly in the north of Peru) and their credits:

    emergency in the district (INDECI) x how exposed the activity is x how vulnerable the
    business is  ->  income falls (and recovers over months)
    income vs. debt service (Caja + other institutions)  ->  pays, pays late or stops paying
    stress + propensity to borrow  ->  new loans elsewhere (over-indebtedness)

The hidden parameters (exposure of each activity, vulnerability of each kind of premises,
payment discipline, propensity to borrow) are NOT written to the output: the model only sees
what a bank would see (activity, premises, income, debt, arrears) and has to learn the effect.
"""

import json
from dataclasses import asdict, dataclass
from pathlib import Path

import numpy as np
import polars as pl
from numpy.typing import NDArray

from core.modules.credit_risk.domain.entities import PortfolioSettings, PortfolioSummary
from core.modules.credit_risk.domain.errors import CreditRiskError
from core.modules.credit_risk.domain.sbs import (
    CATEGORY_LABELS,
    DEFAULT_POLICY,
    CreditType,
    ProvisionPolicy,
    RiskCategory,
)
from core.modules.credit_risk.infrastructure.adapters.provisioning import (
    CREDIT_TYPES,
    TYPE_INDEX,
    buckets_of,
    category_table,
    provisions,
    rate_table,
    split_parts,
)
from core.modules.risk_model.domain.forecast import add_months, months_between

CLIENTS_FILE = "clientes.parquet"
CREDITS_FILE = "creditos.parquet"
SNAPSHOT_FILE = "snapshot_mensual.parquet"
ADVISORS_FILE = "asesores.parquet"
SETTINGS_FILE = "settings.json"

# Where the clients are (share of clients per department; the rest of the country is not used).
DEPARTMENT_WEIGHTS: dict[str, float] = {
    "LA LIBERTAD": 0.40,
    "LAMBAYEQUE": 0.10,
    "PIURA": 0.10,
    "CAJAMARCA": 0.08,
    "ANCASH": 0.08,
    "LIMA": 0.06,
    "SAN MARTIN": 0.04,
    "TUMBES": 0.03,
    "AMAZONAS": 0.02,
    "ICA": 0.02,
    "AREQUIPA": 0.02,
    "JUNIN": 0.02,
    "HUANUCO": 0.01,
    "CUSCO": 0.01,
    "UCAYALI": 0.01,
}


@dataclass(frozen=True, slots=True)
class Activity:
    rubro: str
    ciiu: str
    exposure: float  # hidden: how much a rain emergency hits the income (0..1)
    persistence: float  # hidden: share of the damage still there the next month
    income: float  # median monthly net income, soles
    weight_business: float  # share among natural persons with a business
    weight_company: float  # share among companies
    premises: dict[str, float]  # tipo_local -> probability


BUSINESS: tuple[Activity, ...] = (
    Activity(
        "cultivo de arroz", "0112", 0.90, 0.80, 2600, 0.08, 0.10, {"sin_local": 0.7, "propio": 0.3}
    ),
    Activity(
        "cultivo de caña de azúcar",
        "0114",
        0.70,
        0.75,
        2400,
        0.04,
        0.06,
        {"sin_local": 0.6, "propio": 0.4},
    ),
    Activity(
        "cultivo de hortalizas y frutas",
        "0113",
        0.85,
        0.75,
        2000,
        0.06,
        0.05,
        {"sin_local": 0.7, "propio": 0.3},
    ),
    Activity(
        "crianza de animales",
        "0144",
        0.60,
        0.65,
        1800,
        0.06,
        0.03,
        {"sin_local": 0.4, "propio": 0.6},
    ),
    Activity(
        "pesca artesanal", "0311", 0.70, 0.55, 2200, 0.03, 0.02, {"sin_local": 0.8, "propio": 0.2}
    ),
    Activity(
        "transporte de carga",
        "4923",
        0.70,
        0.55,
        3500,
        0.06,
        0.12,
        {"sin_local": 0.6, "propio": 0.4},
    ),
    Activity(
        "transporte de pasajeros",
        "4922",
        0.55,
        0.45,
        1900,
        0.08,
        0.03,
        {"sin_local": 0.9, "propio": 0.1},
    ),
    Activity(
        "construcción y acabados",
        "4390",
        0.55,
        0.50,
        2800,
        0.05,
        0.10,
        {"sin_local": 0.5, "alquilado": 0.3, "propio": 0.2},
    ),
    Activity(
        "comercio en mercado",
        "4721",
        0.50,
        0.45,
        2100,
        0.12,
        0.03,
        {"puesto_mercado": 0.8, "alquilado": 0.2},
    ),
    Activity("comercio ambulatorio", "4789", 0.60, 0.40, 1500, 0.05, 0.0, {"ambulante": 1.0}),
    Activity(
        "bodega y abarrotes",
        "4711",
        0.30,
        0.40,
        2300,
        0.14,
        0.05,
        {"propio": 0.5, "alquilado": 0.5},
    ),
    Activity(
        "restaurante y venta de comida",
        "5610",
        0.40,
        0.40,
        2500,
        0.09,
        0.08,
        {"alquilado": 0.5, "propio": 0.3, "ambulante": 0.2},
    ),
    Activity(
        "ferretería y materiales",
        "4752",
        0.35,
        0.40,
        3200,
        0.04,
        0.10,
        {"propio": 0.5, "alquilado": 0.5},
    ),
    Activity(
        "confección textil", "1410", 0.20, 0.35, 2200, 0.05, 0.08, {"propio": 0.5, "alquilado": 0.5}
    ),
    Activity(
        "calzado y cuero", "1520", 0.20, 0.35, 2300, 0.04, 0.07, {"propio": 0.5, "alquilado": 0.5}
    ),
    Activity(
        "talleres y servicios técnicos",
        "9529",
        0.30,
        0.40,
        2000,
        0.06,
        0.08,
        {"alquilado": 0.6, "propio": 0.4},
    ),
)
OFFICE_TRADES = frozenset(
    {"transporte de pasajeros", "construcción y acabados", "talleres y servicios técnicos"}
)
# Employees: (rubro, ciiu, exposure, persistence, income, weight, fuente_ingreso)
EMPLOYEES: tuple[tuple[str, str, float, float, float, float, str], ...] = (
    (
        "empleo público (educación, salud, administración)",
        "8411",
        0.04,
        0.3,
        2900,
        0.40,
        "empleo_publico",
    ),
    ("empleo privado en agroindustria", "0113", 0.45, 0.6, 1900, 0.25, "empleo_privado"),
    ("empleo privado en comercio y servicios", "4711", 0.15, 0.4, 2100, 0.35, "empleo_privado"),
)


def hidden_exposure_by_rubro() -> dict[str, float]:
    """The secret the generator keeps from the model: how hard a rain emergency hits the
    income of each activity (0..1). Only for checking what the model learned."""
    out = {a.rubro: a.exposure for a in BUSINESS}
    out.update({row[0]: row[2] for row in EMPLOYEES})
    return out


PREMISES_VULNERABILITY: dict[str, float] = {
    "propio": 0.80,
    "alquilado": 1.00,
    "puesto_mercado": 1.15,
    "ambulante": 1.35,
    "sin_local": 1.10,
    "no_aplica": 0.70,
}

# (amount as months of income low/high, clip low/high, term low/high, TEA low/high)
CREDIT_TERMS: dict[CreditType, tuple[float, float, float, float, int, int, float, float]] = {
    CreditType.MICROEMPRESA: (2, 7, 1_000, 20_000, 6, 24, 0.35, 0.55),
    CreditType.PEQUENA_EMPRESA: (5, 14, 20_000, 300_000, 12, 48, 0.20, 0.32),
    CreditType.MEDIANA_EMPRESA: (8, 20, 300_000, 1_500_000, 24, 60, 0.12, 0.18),
    CreditType.CONSUMO_NO_REVOLVENTE: (1, 6, 1_000, 40_000, 12, 48, 0.25, 0.45),
    CreditType.CONSUMO_REVOLVENTE: (0.5, 2.5, 500, 8_000, 12, 12, 0.60, 0.80),
    CreditType.HIPOTECARIO: (25, 60, 50_000, 350_000, 120, 240, 0.09, 0.12),
    CreditType.CORPORATIVO: (10, 20, 1_500_000, 5_000_000, 24, 60, 0.08, 0.12),
    CreditType.GRANDE_EMPRESA: (10, 20, 1_500_000, 5_000_000, 24, 60, 0.09, 0.13),
}

FIRST_NAMES = [
    "José",
    "Luis",
    "Juan",
    "Carlos",
    "Miguel",
    "Jorge",
    "Víctor",
    "Pedro",
    "César",
    "Manuel",
    "Javier",
    "Luis",
    "Segundo",
    "Wilmer",
    "Walter",
    "Edwin",
    "Roberto",
    "Julio",
    "Óscar",
    "Raúl",
    "María",
    "Rosa",
    "Ana",
    "Carmen",
    "Juana",
    "Luz",
    "Elena",
    "Gladys",
    "Silvia",
    "Patricia",
    "Flor",
    "Milagros",
    "Yolanda",
    "Isabel",
    "Teresa",
    "Marleny",
    "Sonia",
    "Katherine",
    "Diana",
    "Lucía",
    "Santos",
]
LAST_NAMES = [
    "Quispe",
    "Flores",
    "Sánchez",
    "Rodríguez",
    "García",
    "Rojas",
    "Díaz",
    "Torres",
    "Chávez",
    "Ramírez",
    "Mendoza",
    "Vásquez",
    "Castillo",
    "Romero",
    "Cruz",
    "Gutiérrez",
    "Reyes",
    "Ruiz",
    "Paredes",
    "Alvarado",
    "Huamán",
    "Mercado",
    "Vargas",
    "Ríos",
    "Castro",
    "Rivera",
    "Salazar",
    "Aguilar",
    "Medina",
    "Campos",
    "Cabrera",
    "Valverde",
    "Benites",
    "Polo",
    "Alfaro",
    "Lázaro",
    "Moreno",
    "Gonzales",
    "Avalos",
    "Ulloa",
    "Cotrina",
    "Rebaza",
    "Saavedra",
    "Vera",
    "Zavaleta",
    "Pretell",
    "Cerna",
    "Bazán",
]
COMPANY_PREFIX = (
    "Inversiones",
    "Negocios",
    "Comercial",
    "Agroindustrias",
    "Transportes",
    "Servicios Generales",
    "Distribuidora",
    "Corporación",
)
COMPANY_SUFFIX = ("S.A.C.", "E.I.R.L.", "S.R.L.")


class InvalidPortfolioSettingsError(CreditRiskError, ValueError):
    pass


def _sigmoid(z: NDArray[np.float64]) -> NDArray[np.float64]:
    return np.asarray(1.0 / (1.0 + np.exp(-z)), dtype=np.float64)


def _annuity(
    amount: NDArray[np.float64], rate: NDArray[np.float64], n: NDArray[np.float64]
) -> NDArray[np.float64]:
    n = np.maximum(n, 1.0)
    return np.asarray(amount * rate / (1.0 - (1.0 + rate) ** (-n)), dtype=np.float64)


def _balance_after(
    amount: NDArray[np.float64],
    rate: NDArray[np.float64],
    n: NDArray[np.float64],
    paid: NDArray[np.float64],
) -> NDArray[np.float64]:
    """French amortization: balance after ``paid`` of ``n`` installments."""
    growth = (1.0 + rate) ** paid
    cuota = _annuity(amount, rate, n)
    return np.asarray(
        np.maximum(amount * growth - cuota * (growth - 1.0) / rate, 0.0), dtype=np.float64
    )


@dataclass
class _Credits:
    """Flat arrays, one entry per credit ever created (active or not)."""

    client: list[int]
    slot: list[int]
    kind: list[int]
    amount: list[float]
    rate: list[float]
    term: list[int]
    start: list[int]
    preferred: list[float]
    fast: list[float]
    self_liq: list[float]
    eligible: list[int]
    pledge: list[int]


class SyntheticPortfolioGenerator:
    """``PortfolioGeneratorPort`` over the district x month risk dataset (climate history)."""

    def __init__(self, climate_dataset: Path, policy: ProvisionPolicy = DEFAULT_POLICY):
        self._climate_dataset = climate_dataset
        self._policy = policy

    # -- climate ---------------------------------------------------------------------------

    def _climate(self) -> pl.DataFrame:
        if not self._climate_dataset.is_file():
            raise CreditRiskError(f"no existe el dataset de clima {self._climate_dataset}")
        return pl.read_parquet(
            self._climate_dataset,
            columns=[
                "ubigeo",
                "departamento",
                "provincia",
                "distrito",
                "periodo",
                "emergencia_lluvias",
                "lluvia_ratio_clim",
                "poblacion",
                "latitud",
                "longitud",
            ],
        )

    # -- main ------------------------------------------------------------------------------

    def generate(self, settings: PortfolioSettings, output_dir: str) -> PortfolioSummary:
        if settings.clients < 10:
            raise InvalidPortfolioSettingsError("se necesitan al menos 10 clientes")
        climate = self._climate()
        last = settings.last_period or str(climate["periodo"].max())
        first = settings.first_period
        if months_between(first, last) < 24:
            raise InvalidPortfolioSettingsError("se necesitan al menos 24 meses de historia")
        sim_start = add_months(first, -settings.burn_in_months)
        periods = [add_months(sim_start, k) for k in range(months_between(sim_start, last) + 1)]
        if str(climate["periodo"].min()) > sim_start:
            raise InvalidPortfolioSettingsError("el clima no cubre el periodo pedido")
        rng = np.random.default_rng(settings.seed)

        districts = (
            climate.filter(pl.col("periodo") == last)
            .select(
                "ubigeo",
                "departamento",
                "provincia",
                "distrito",
                "poblacion",
                "latitud",
                "longitud",
            )
            .sort("ubigeo")
        )
        clients, advisors = self._clients(districts, settings, first, last, rng)
        ubigeos = districts["ubigeo"].to_list()
        u_index = {u: i for i, u in enumerate(ubigeos)}
        shock = self._shock_matrix(climate, ubigeos, periods)

        snapshot, credits = self._simulate(clients, u_index, shock, periods, first, rng)
        out = Path(output_dir)
        out.mkdir(parents=True, exist_ok=True)
        files = []
        for name, frame in (
            (CLIENTS_FILE, clients.drop(_HIDDEN)),
            (CREDITS_FILE, credits),
            (SNAPSHOT_FILE, snapshot),
            (ADVISORS_FILE, advisors),
        ):
            path = out / name
            frame.write_parquet(path)
            files.append(str(path))
        meta = {
            "settings": asdict(settings),
            "last_period": last,
            "climate_dataset": str(self._climate_dataset),
            "synthetic": True,
        }
        (out / SETTINGS_FILE).write_text(json.dumps(meta, indent=2), encoding="utf-8")
        files.append(str(out / SETTINGS_FILE))
        files.append(self._readme(out, clients, credits, snapshot, first, last))

        last_rows = snapshot.filter(pl.col("periodo") == last)
        shares = (
            last_rows.group_by("categoria")
            .len()
            .with_columns((pl.col("len") / last_rows.height).alias("share"))
        )
        share_map = {str(r["categoria"]): float(r["share"]) for r in shares.to_dicts()}
        return PortfolioSummary(
            output_dir=str(out),
            clients=clients.height,
            credits=credits.height,
            snapshot_rows=snapshot.height,
            first_period=first,
            last_period=last,
            files=tuple(files),
            last_month_categories={
                label: share_map.get(label, 0.0) for label in CATEGORY_LABELS.values()
            },
            arrears_over_30=float(np.mean(last_rows["dias_atraso"].to_numpy() > 30)),
        )

    # -- clients ---------------------------------------------------------------------------

    def _clients(
        self,
        districts: pl.DataFrame,
        settings: PortfolioSettings,
        first: str,
        last: str,
        rng: np.random.Generator,
    ) -> tuple[pl.DataFrame, pl.DataFrame]:
        n = settings.clients
        deps = [d for d in DEPARTMENT_WEIGHTS if d in set(districts["departamento"].to_list())]
        if not deps:
            raise InvalidPortfolioSettingsError("el clima no tiene los departamentos de la cartera")
        dep_w = np.array([DEPARTMENT_WEIGHTS[d] for d in deps])
        dep_pick = rng.choice(len(deps), size=n, p=dep_w / dep_w.sum())
        rows = districts.to_dicts()
        by_dep: dict[str, list[int]] = {}
        for i, r in enumerate(rows):
            by_dep.setdefault(str(r["departamento"]), []).append(i)
        business_idx = np.empty(n, dtype=np.int64)
        for k, dep in enumerate(deps):
            members = np.array(by_dep[dep])
            pop = np.array([max(float(rows[i]["poblacion"] or 1.0), 1.0) for i in members])
            w = pop**0.9
            chosen = dep_pick == k
            business_idx[chosen] = rng.choice(members, size=int(chosen.sum()), p=w / w.sum())
        # home: same district mostly, else another district of the same province
        by_prov: dict[str, list[int]] = {}
        for i, r in enumerate(rows):
            by_prov.setdefault(str(r["provincia"]) + str(r["departamento"]), []).append(i)
        home_idx = business_idx.copy()
        moved = rng.random(n) < 0.15
        for mover in np.flatnonzero(moved).tolist():
            r = rows[business_idx[mover]]
            options = by_prov[str(r["provincia"]) + str(r["departamento"])]
            home_idx[mover] = options[rng.integers(len(options))]

        persona = rng.choice(
            ["natural_con_negocio", "dependiente", "empresa"], size=n, p=[0.68, 0.27, 0.05]
        )
        rubro, ciiu, fuente, local = [], [], [], []
        exposure = np.zeros(n)
        persistence = np.zeros(n)
        income = np.zeros(n)
        workers = np.zeros(n, dtype=np.int64)
        bw = np.array([a.weight_business for a in BUSINESS])
        cw = np.array([a.weight_company for a in BUSINESS])
        ew = np.array([e[5] for e in EMPLOYEES])
        for c in range(n):
            if persona[c] == "dependiente":
                e = EMPLOYEES[rng.choice(len(EMPLOYEES), p=ew / ew.sum())]
                rubro.append(e[0])
                ciiu.append(e[1])
                exposure[c], persistence[c], income[c] = e[2], e[3], e[4]
                fuente.append(e[6])
                local.append("no_aplica")
                continue
            weights = bw if persona[c] == "natural_con_negocio" else cw
            a = BUSINESS[rng.choice(len(BUSINESS), p=weights / weights.sum())]
            rubro.append(a.rubro)
            ciiu.append(a.ciiu)
            exposure[c], persistence[c], income[c] = a.exposure, a.persistence, a.income
            names = list(a.premises)
            probs = np.array(list(a.premises.values()))
            local.append(names[rng.choice(len(names), p=probs / probs.sum())])
            if persona[c] == "empresa":
                fuente.append("negocio_propio")
                workers[c] = 4 + rng.poisson(12)
            else:
                trade = a.rubro in OFFICE_TRADES and rng.random() < 0.6
                fuente.append("oficio_independiente" if trade else "negocio_propio")
                workers[c] = 1 + rng.poisson(0.9)
        base_income = income * rng.lognormal(0.0, 0.35, n)
        base_income = np.where(
            persona == "empresa",
            base_income * rng.uniform(5, 12, n),
            base_income * (1 + 0.15 * np.maximum(workers - 1, 0)),
        )
        base_income = np.round(np.maximum(base_income, 930.0), 2)  # minimum wage floor

        horizon = months_between(first, last)
        joins_late = rng.random(n) < 0.25
        alta_offset = np.where(
            joins_late,
            rng.integers(0, max(horizon - 3, 1), n),  # months after ``first``
            -rng.integers(1, 120, n),
        )
        activity_months = np.where(
            persona == "dependiente", rng.integers(6, 240, n), rng.integers(12, 360, n)
        )
        alta = [add_months(first, int(o)) for o in alta_offset]
        inicio = [
            add_months(first, int(min(o, 0) - m))
            for o, m in zip(alta_offset, activity_months, strict=True)
        ]
        names = []
        for c in range(n):
            if persona[c] == "empresa":
                names.append(
                    f"{COMPANY_PREFIX[rng.integers(len(COMPANY_PREFIX))]} "
                    f"{LAST_NAMES[rng.integers(len(LAST_NAMES))]} "
                    f"{COMPANY_SUFFIX[rng.integers(len(COMPANY_SUFFIX))]}"
                )
            else:
                names.append(
                    f"{FIRST_NAMES[rng.integers(len(FIRST_NAMES))]} "
                    f"{LAST_NAMES[rng.integers(len(LAST_NAMES))]} "
                    f"{LAST_NAMES[rng.integers(len(LAST_NAMES))]}"
                )
        biz = [rows[i] for i in business_idx]
        agencia = [f"AG-{str(r['ubigeo'])[:4]}" for r in biz]
        # advisors: about one per 45 clients of the agency
        agencies = sorted(set(agencia))
        asesor = [""] * n
        advisor_rows = []
        for ag in agencies:
            clients_of = [c for c in range(n) if agencia[c] == ag]
            k = max(1, round(len(clients_of) / 45))
            ids = [f"AS-{ag[3:]}-{j + 1:02d}" for j in range(k)]
            for a_id in ids:
                advisor_rows.append(
                    {
                        "asesor_id": a_id,
                        "agencia_id": ag,
                        "nombre_asesor": f"{FIRST_NAMES[rng.integers(len(FIRST_NAMES))]} "
                        f"{LAST_NAMES[rng.integers(len(LAST_NAMES))]}",
                    }
                )
            for c in clients_of:
                asesor[c] = ids[rng.integers(k)]
        clients = pl.DataFrame(
            {
                "cliente_id": [f"CL{c + 1:06d}" for c in range(n)],
                "nombre_cliente": names,
                "tipo_persona": persona.tolist(),
                "fuente_ingreso": fuente,
                "ciiu_codigo": ciiu,
                "rubro_actividad": rubro,
                "ubigeo_negocio": [str(r["ubigeo"]) for r in biz],
                "ubigeo_domicilio": [str(rows[i]["ubigeo"]) for i in home_idx],
                "latitud": [float(r["latitud"]) + float(rng.normal(0, 0.01)) for r in biz],
                "longitud": [float(r["longitud"]) + float(rng.normal(0, 0.01)) for r in biz],
                "tipo_local": local,
                "num_trabajadores": workers,
                "fecha_inicio_actividad": inicio,
                "fecha_alta_cliente": alta,
                "canal_contacto": rng.choice(
                    ["whatsapp", "sms", "llamada"], size=n, p=[0.62, 0.18, 0.20]
                ).tolist(),
                "agencia_id": agencia,
                "asesor_id": asesor,
                # hidden (dropped before writing)
                "_ingreso_base": base_income,
                "_exposicion": exposure,
                "_persistencia": persistence,
                "_vulnerabilidad": [PREMISES_VULNERABILITY[x] for x in local],
                "_disciplina": rng.beta(7, 2, n),
                "_propension": rng.beta(2, 8, n),
                "_alta_offset": alta_offset,
            }
        )
        return clients, pl.DataFrame(advisor_rows)

    # -- climate shock -----------------------------------------------------------------------

    @staticmethod
    def _shock_matrix(
        climate: pl.DataFrame, ubigeos: list[str], periods: list[str]
    ) -> NDArray[np.float64]:
        """shock[district, month] in [0, 1]: an emergency (0.55..1 by how anomalous the rain
        was) or a smaller hit from very heavy rain without a registered emergency."""
        frame = climate.filter(pl.col("periodo").is_in(periods)).select(
            "ubigeo", "periodo", "emergencia_lluvias", "lluvia_ratio_clim"
        )
        u_idx = {u: i for i, u in enumerate(ubigeos)}
        p_idx = {p: i for i, p in enumerate(periods)}
        out = np.zeros((len(ubigeos), len(periods)))
        e = frame["emergencia_lluvias"].fill_null(0).cast(pl.Float64).to_numpy()
        ratio = frame["lluvia_ratio_clim"].fill_null(1.0).cast(pl.Float64).to_numpy()
        heavy = np.clip((ratio - 1.0) / 2.0, 0, 1)
        value = e * (0.55 + 0.45 * heavy) + (1 - e) * 0.12 * np.clip((ratio - 1.8) / 2.0, 0, 1)
        rows = np.array([u_idx.get(u, -1) for u in frame["ubigeo"].to_list()])
        cols = np.array([p_idx[p] for p in frame["periodo"].to_list()])
        ok = rows >= 0
        out[rows[ok], cols[ok]] = value[ok]
        return out

    # -- credits -----------------------------------------------------------------------------

    @staticmethod
    def _credit_type(persona: str, income: float, rng: np.random.Generator) -> CreditType:
        if persona == "dependiente":
            options = [
                CreditType.CONSUMO_NO_REVOLVENTE,
                CreditType.HIPOTECARIO,
                CreditType.CONSUMO_REVOLVENTE,
            ]
            p = [0.82, 0.12, 0.06] if income > 1800 else [0.92, 0.0, 0.08]
        elif persona == "empresa":
            options = [CreditType.PEQUENA_EMPRESA, CreditType.MEDIANA_EMPRESA]
            p = [0.85, 0.15]
        else:
            options = [
                CreditType.MICROEMPRESA,
                CreditType.PEQUENA_EMPRESA,
                CreditType.CONSUMO_NO_REVOLVENTE,
            ]
            p = [0.80, 0.12, 0.08] if income > 3500 else [0.90, 0.02, 0.08]
        return options[int(rng.choice(len(options), p=np.array(p) / sum(p)))]

    @staticmethod
    def _new_credit(
        credits: _Credits,
        client: int,
        slot: int,
        kind: CreditType,
        income: float,
        fuente: str,
        start: int,
        rng: np.random.Generator,
        scale: float = 1.0,
    ) -> int:
        low_m, high_m, low, high, t_low, t_high, r_low, r_high = CREDIT_TERMS[kind]
        amount = float(np.clip(income * rng.uniform(low_m, high_m) * scale, low, high))
        term = int(rng.integers(t_low, t_high + 1))
        tea = float(rng.uniform(r_low, r_high))
        rate = (1 + tea) ** (1 / 12) - 1
        cuota = float(_annuity(np.array([amount]), np.array([rate]), np.array([term]))[0])
        if cuota > 0.40 * income and kind is not CreditType.HIPOTECARIO:  # affordability
            amount *= 0.40 * income / cuota
        preferred = fast = self_liq = 0.0
        eligible = pledge = 0
        u = rng.random()
        if kind is CreditType.HIPOTECARIO:
            preferred = amount * rng.uniform(1.0, 1.3)
        elif kind in (CreditType.PEQUENA_EMPRESA, CreditType.MEDIANA_EMPRESA):
            if u < 0.45:
                preferred = amount * rng.uniform(0.5, 1.2)
            elif u < 0.55:
                self_liq = amount * rng.uniform(0.1, 0.5)
        elif kind is CreditType.MICROEMPRESA:
            if u < 0.12:
                preferred = amount * rng.uniform(0.3, 1.0)
            elif u < 0.17:
                self_liq = amount * rng.uniform(0.1, 0.4)
        elif kind is CreditType.CONSUMO_NO_REVOLVENTE:
            if fuente == "empleo_publico" and u < 0.7:
                eligible = 1
                fast = amount
            elif u > 0.95:
                self_liq = amount * rng.uniform(0.2, 0.6)
        elif kind is CreditType.CONSUMO_REVOLVENTE and u < 0.15:
            pledge = 1
            preferred = amount * rng.uniform(0.8, 1.2)
        credits.client.append(client)
        credits.slot.append(slot)
        credits.kind.append(TYPE_INDEX[kind.value])
        credits.amount.append(round(amount, 2))
        credits.rate.append(rate)
        credits.term.append(term)
        credits.start.append(start)
        credits.preferred.append(round(preferred, 2))
        credits.fast.append(round(fast, 2))
        credits.self_liq.append(round(self_liq, 2))
        credits.eligible.append(eligible)
        credits.pledge.append(pledge)
        return len(credits.client) - 1

    # -- simulation --------------------------------------------------------------------------

    def _simulate(
        self,
        clients: pl.DataFrame,
        u_index: dict[str, int],
        shock: NDArray[np.float64],
        periods: list[str],
        first: str,
        rng: np.random.Generator,
    ) -> tuple[pl.DataFrame, pl.DataFrame]:
        n = clients.height
        T = len(periods)
        first_t = periods.index(first)
        persona = clients["tipo_persona"].to_list()
        fuente = clients["fuente_ingreso"].to_list()
        base = clients["_ingreso_base"].to_numpy().astype(np.float64)
        exposure = clients["_exposicion"].to_numpy()
        persistence = clients["_persistencia"].to_numpy()
        vulnerability = clients["_vulnerabilidad"].to_numpy()
        discipline = clients["_disciplina"].to_numpy()
        propensity = clients["_propension"].to_numpy()
        biz_u = np.array([u_index[u] for u in clients["ubigeo_negocio"].to_list()])
        home_u = np.array([u_index[u] for u in clients["ubigeo_domicilio"].to_list()])
        join_t = first_t + clients["_alta_offset"].to_numpy()  # may be negative: already client
        margin = np.where(np.array(persona) == "dependiente", 0.45, 0.55)

        credits = _Credits([], [], [], [], [], [], [], [], [], [], [], [])
        slots_per_client = rng.choice([1, 2, 3], size=n, p=[0.68, 0.25, 0.07])
        # state per credit (grown as credits are created)
        balance: list[float] = []
        remaining: list[int] = []
        days: list[int] = []
        reprog: list[int] = []
        alive: list[bool] = []
        for c in range(n):
            for s in range(int(slots_per_client[c])):
                kind = self._credit_type(persona[c], float(base[c]), rng)
                if s > 0 and kind is CreditType.HIPOTECARIO:
                    kind = CreditType.CONSUMO_NO_REVOLVENTE
                start = int(max(join_t[c], 0))
                k = self._new_credit(
                    credits,
                    c,
                    s,
                    kind,
                    float(base[c]),
                    fuente[c],
                    start,
                    rng,
                    scale=0.8 if s else 1.0,
                )
                term = credits.term[k]
                elapsed = int(rng.integers(0, max(term - 1, 1))) if join_t[c] <= 0 else 0
                opening = float(
                    _balance_after(
                        np.array([credits.amount[k]]),
                        np.array([credits.rate[k]]),
                        np.array([float(term)]),
                        np.array([float(elapsed)]),
                    )[0]
                )
                credits.start[k] = start - elapsed
                balance.append(opening)
                remaining.append(term - elapsed)
                days.append(0)
                reprog.append(0)
                alive.append(True)

        other_debt = np.where(rng.random(n) < 0.55, 0.0, base * rng.uniform(1, 8, n))
        other_cuota = np.where(other_debt > 0, other_debt / rng.uniform(10, 24, n), 0.0)
        other_entities = np.where(
            other_debt > 0, rng.choice([1, 2, 3, 4], size=n, p=[0.55, 0.28, 0.12, 0.05]), 0
        )
        loss_clim = np.zeros(n)
        loss_idio = np.zeros(n)
        written_off = np.zeros(n, dtype=bool)
        income_hist = np.tile(base, (6, 1))  # last 6 months of income

        rates = rate_table(self._policy)
        categories = category_table()
        records: dict[str, list[object]] = {k: [] for k in _SNAPSHOT_COLUMNS}

        for t in range(T):
            # climate hits the income; the damage fades month by month
            hit = shock[biz_u, t] + 0.3 * shock[home_u, t] * (home_u != biz_u)
            new_loss = exposure * vulnerability * np.minimum(hit, 1.0) * rng.uniform(0.7, 1.2, n)
            loss_clim = np.maximum(loss_clim * persistence, new_loss)
            idio = rng.random(n) < 0.004
            loss_idio = np.where(idio, rng.uniform(0.3, 0.8, n), loss_idio * 0.8)
            loss = np.minimum(loss_clim + loss_idio, 0.92)
            base *= 1.002
            income = base * (1.0 - loss) * rng.lognormal(0.0, 0.07, n)
            income_hist = np.vstack([income_hist[1:], income])

            k_all = np.arange(len(balance))
            active = np.array(alive) & (np.array(credits.start) <= t) if len(k_all) else k_all
            idx = np.flatnonzero(active)
            cl = np.array(credits.client)[idx]
            kinds = np.array(credits.kind)[idx]
            rate_k = np.array(credits.rate)[idx]
            bal = np.array(balance)[idx]
            rem = np.array(remaining)[idx]
            d = np.array(days)[idx]
            cuota = np.where(rem > 0, _annuity(bal, rate_k, rem.astype(np.float64)), 0.0)
            # a credit with nothing left to repay but still in arrears owes its balance
            cuota = np.where((rem <= 0) & (bal > 0), bal, cuota)
            caja_due = np.bincount(cl, weights=cuota, minlength=n)
            max_days = np.zeros(n)
            np.maximum.at(max_days, cl, d)

            # other institutions: stress and the urge to borrow (over-indebtedness)
            stressed = np.minimum(1.0, loss + 0.5 * (max_days > 0))
            p_borrow = 0.003 + 0.015 * propensity + 0.35 * propensity * stressed
            borrow = (rng.random(n) < p_borrow) & (t >= join_t)
            new_amount = base * rng.uniform(1, 4, n)
            other_debt = np.where(borrow, other_debt + new_amount, other_debt)
            other_cuota = np.where(
                borrow, other_cuota + new_amount / rng.uniform(10, 20, n), other_cuota
            )
            other_entities = np.where(
                borrow & ((other_entities == 0) | (rng.random(n) < 0.7)),
                other_entities + 1,
                other_entities,
            )
            new_credits = borrow.astype(np.int64)

            available = income * margin - other_cuota
            coverage = np.where(caja_due > 0, available / np.maximum(caja_due, 1e-9), 5.0)
            score = (
                3.5 * (np.clip(coverage, -2, 4) - 1.0)
                + 4.0 * (discipline - 0.78)
                + 3.1
                - 0.02 * np.minimum(max_days, 150)
                - 3.0 * loss_clim  # disruption: harvest lost, roads cut, premises flooded
            )
            p_full = _sigmoid(score)
            u = rng.random(n)
            pays_full = u < p_full
            pays_part = (~pays_full) & (u < p_full + (1 - p_full) * 0.5)

            # other debts amortize when the client pays
            paid_other = pays_full | pays_part
            other_debt = np.where(
                paid_other, np.maximum(other_debt - 0.75 * other_cuota, 0.0), other_debt
            )
            finished = (other_debt <= 0) | ((rng.random(n) < 1 / 30) & (other_entities > 1))
            shrink = np.where(
                other_entities > 0, (other_entities - 1) / np.maximum(other_entities, 1), 0.0
            )
            other_cuota = np.where(
                other_debt <= 0, 0.0, np.where(finished, other_cuota * shrink, other_cuota)
            )
            other_debt = np.where(finished & (other_debt > 0), other_debt * shrink, other_debt)
            other_entities = np.where(
                other_debt <= 0,
                0,
                np.where(finished, np.maximum(other_entities - 1, 0), other_entities),
            )

            # Caja credits
            full_k = pays_full[cl]
            part_k = pays_part[cl]
            late_q = 0.06 + 0.25 * (1 - p_full[cl])
            m = idx.size
            r = rng.random(m)
            catch_up = r < (0.7 + 0.25 * np.clip(coverage[cl] - 1, 0, 1))
            new_days = d.copy()
            first_miss = rng.choice(np.arange(1, 31), size=m)
            short = rng.integers(1, 9, size=m)
            current = d == 0
            new_days = np.where(
                current & full_k, np.where(rng.random(m) < late_q, short, 0), new_days
            )
            new_days = np.where(
                current & ~full_k, np.where(rng.random(m) < 0.4, short, first_miss), new_days
            )
            behind = ~current
            new_days = np.where(behind & full_k & catch_up, 0, new_days)
            new_days = np.where(
                behind & ~full_k & ~part_k, d + 30 + rng.integers(-3, 4, m), new_days
            )
            new_days = np.maximum(new_days, 0)
            # installments paid this month and the principal they repay
            paid = np.where(
                full_k & (behind & catch_up),
                1 + (d + 29) // 30,
                np.where(full_k | (part_k & behind), 1, 0),
            )
            interest = bal * rate_k
            principal = np.maximum(cuota - interest, 0.0) * paid
            principal = np.where(rem <= 0, np.where(paid > 0, bal, 0.0), principal)
            new_bal = np.maximum(bal - principal, 0.0)
            new_rem = rem - paid

            # reprogramming after an emergency for clients still (almost) up to date
            zone_hit = hit[cl] >= 0.4
            can_reprog = (
                zone_hit & (new_days <= 30) & (np.array(reprog)[idx] == 0) & (loss_clim[cl] > 0.2)
            )
            do_reprog = can_reprog & (rng.random(m) < 0.2)
            new_days = np.where(do_reprog, 0, new_days)
            new_rem = np.where(do_reprog, np.maximum(new_rem, 0) + 3, new_rem)

            for j, k in enumerate(idx.tolist()):
                balance[k] = float(new_bal[j])
                remaining[k] = int(new_rem[j])
                days[k] = int(new_days[j])
                if do_reprog[j]:
                    reprog[k] = 1

            # write the month (after the burn-in)
            if t >= first_t:
                period = periods[t]
                ok = new_bal > 0.5
                rows = idx[ok]
                c_rows = cl[ok]
                d_rows = new_days[ok]
                b_rows = new_bal[ok]
                parts = split_parts(
                    b_rows,
                    np.array(credits.preferred)[rows],
                    np.array(credits.fast)[rows],
                    np.array(credits.self_liq)[rows],
                )
                bucket = buckets_of(d_rows)
                kind_rows = kinds[ok]
                elig = np.array(credits.eligible)[rows]
                pled = np.array(credits.pledge)[rows]
                prov = provisions(parts, kind_rows, elig, pled, bucket, rates)
                caja_balance = np.bincount(c_rows, weights=b_rows, minlength=n)
                total_cuota = caja_due + other_cuota
                started_now = np.bincount(cl[np.array(credits.start)[idx] == t], minlength=n)
                labels = np.array([c.label for c in RiskCategory])
                columns: dict[str, list[object]] = {
                    "credito_id": [f"CR{int(k) + 1:07d}" for k in rows],
                    "cliente_id": [f"CL{int(c) + 1:06d}" for c in c_rows],
                    "periodo": [period] * rows.size,
                    "saldo_capital": np.round(b_rows, 2).tolist(),
                    "dias_atraso": d_rows.astype(np.int64).tolist(),
                    "cuota_mensual": np.round(cuota[ok], 2).tolist(),
                    "sk_sin_garantia": np.round(parts[:, 0], 2).tolist(),
                    "sk_gar_preferida": np.round(parts[:, 1], 2).tolist(),
                    "sk_gar_muy_rapida": np.round(parts[:, 2], 2).tolist(),
                    "sk_gar_autoliquidable": np.round(parts[:, 3], 2).tolist(),
                    "ingreso_mensual": np.round(income[c_rows], 2).tolist(),
                    "deuda_total_sistema": np.round(
                        caja_balance[c_rows] + other_debt[c_rows], 2
                    ).tolist(),
                    "num_entidades": (1 + other_entities[c_rows]).astype(np.int64).tolist(),
                    "ratio_cuota_ingreso": np.round(
                        total_cuota[c_rows] / np.maximum(income[c_rows], 1.0), 4
                    ).tolist(),
                    "nuevos_creditos_mes": (new_credits[c_rows] + started_now[c_rows])
                    .astype(np.int64)
                    .tolist(),
                    "fue_reprogramado": np.array(reprog)[rows].astype(np.int64).tolist(),
                    "categoria": labels[categories[kind_rows, bucket]].tolist(),
                    "provision_requerida": np.round(prov, 2).tolist(),
                    "provision_constituida": np.round(prov, 2).tolist(),
                }
                for key, values in columns.items():
                    records[key].extend(values)

            # end of month: close, write off or renew credits
            def open_credit(
                c: int,
                kind: CreditType,
                slot: int,
                scale: float,
                start: int = t + 1,
                income: NDArray[np.float64] = base,
            ) -> None:
                k2 = self._new_credit(
                    credits, c, slot, kind, float(income[c]), fuente[c], start, rng, scale=scale
                )
                balance.append(credits.amount[k2])
                remaining.append(credits.term[k2])
                days.append(0)
                reprog.append(0)
                alive.append(True)

            for j, k in enumerate(idx.tolist()):
                c = int(cl[j])
                if days[k] > 450:  # written off (castigo): leaves the portfolio for good
                    alive[k] = False
                    written_off[c] = True
                    continue
                if balance[k] <= 0.5:
                    alive[k] = False
                    if days[k] <= 8 and rng.random() < 0.85 and t + 1 < T:
                        open_credit(c, CREDIT_TYPES[credits.kind[k]], credits.slot[k], 1.1)
            # former clients in good standing come back for a new credit
            if t + 1 < T:
                has_active = np.zeros(n, dtype=bool)
                live = np.flatnonzero(np.array(alive))
                has_active[np.array(credits.client)[live]] = True
                returning = (~has_active) & (~written_off) & (t >= join_t) & (rng.random(n) < 0.06)
                for back in np.flatnonzero(returning).tolist():
                    kind = self._credit_type(persona[back], float(base[back]), rng)
                    open_credit(back, kind, 0, 1.0)

        snapshot = pl.DataFrame(records, schema=_SNAPSHOT_SCHEMA)
        used = sorted(set(snapshot["credito_id"].to_list()))
        index = {cid: int(cid[2:]) - 1 for cid in used}
        rows_k = [index[cid] for cid in used]
        credits_frame = pl.DataFrame(
            {
                "credito_id": used,
                "cliente_id": [f"CL{credits.client[k] + 1:06d}" for k in rows_k],
                "tipo_credito": [CREDIT_TYPES[credits.kind[k]].value for k in rows_k],
                "monto_desembolsado": [credits.amount[k] for k in rows_k],
                "fecha_desembolso": [add_months(periods[0], credits.start[k]) for k in rows_k],
                "plazo_meses": [credits.term[k] for k in rows_k],
                "tea": [round((1 + credits.rate[k]) ** 12 - 1, 4) for k in rows_k],
                "gar_preferida_monto": [credits.preferred[k] for k in rows_k],
                "gar_muy_rapida_monto": [credits.fast[k] for k in rows_k],
                "gar_autoliquidable_monto": [credits.self_liq[k] for k in rows_k],
                "elegible_planilla": [bool(credits.eligible[k]) for k in rows_k],
                "pignoraticio": [bool(credits.pledge[k]) for k in rows_k],
            }
        )
        return snapshot, credits_frame

    # -- readme ------------------------------------------------------------------------------

    @staticmethod
    def _readme(
        out: Path,
        clients: pl.DataFrame,
        credits: pl.DataFrame,
        snapshot: pl.DataFrame,
        first: str,
        last: str,
    ) -> str:
        last_rows = snapshot.filter(pl.col("periodo") == last)
        text = f"""# Cartera sintética (datos inventados)

- Clientes: {clients.height:,} | créditos: {credits.height:,} | filas mensuales: {snapshot.height:,}
- Periodo: {first} a {last}. Créditos activos en {last}: {last_rows.height:,}
- Ningún dato es real. El clima (emergencias por lluvias de INDECI y lluvia de SENAMHI) sí es
  real: decide en qué meses y distritos los clientes sufren un golpe en sus ingresos.

## Archivos

| Archivo | Una fila por | Columnas |
|---|---|---|
| `{CLIENTS_FILE}` | cliente | {", ".join(clients.drop(_HIDDEN).columns)} |
| `{CREDITS_FILE}` | crédito | {", ".join(credits.columns)} |
| `{SNAPSHOT_FILE}` | crédito x mes | {", ".join(snapshot.columns)} |
| `{ADVISORS_FILE}` | asesor | asesor_id, agencia_id, nombre_asesor |

`sk_sin_garantia + sk_gar_preferida + sk_gar_muy_rapida + sk_gar_autoliquidable = saldo_capital`.
`provision_constituida` = provisión requerida de ese mes (la Caja provisiona lo que pide la SBS).

## Cómo se generó (reglas ocultas, no están en los archivos)

- Cada rubro tiene una exposición al clima (arroz, hortalizas, pesca y transporte de carga alta;
  bodega, textil y empleo público baja) y cada tipo de local una vulnerabilidad (ambulante y
  puesto de mercado más; local propio menos). Una emergencia en el distrito del negocio (o, menos,
  en el del domicilio) baja el ingreso según ambas; el daño dura más en el agro.
- Cada cliente paga, paga una parte o no paga según cuánto de su ingreso le queda para la cuota
  (después de gastos y de sus otras deudas) y su disciplina de pago (oculta).
- Con estrés (ingreso caído o atraso) los clientes con más propensión (oculta) sacan préstamos en
  otras entidades: así aparece el sobreendeudamiento.
- Tras una emergencia, parte de los clientes al día se reprograma (3 meses de gracia).
- Los créditos con más de 450 días se castigan (salen de la cartera); los que terminan al día se
  renuevan con probabilidad 75 %.
"""
        path = out / "README.md"
        path.write_text(text, encoding="utf-8")
        return str(path)


_HIDDEN = [
    "_ingreso_base",
    "_exposicion",
    "_persistencia",
    "_vulnerabilidad",
    "_disciplina",
    "_propension",
    "_alta_offset",
]
_SNAPSHOT_SCHEMA: dict[str, type[pl.DataType]] = {
    "credito_id": pl.String,
    "cliente_id": pl.String,
    "periodo": pl.String,
    "saldo_capital": pl.Float64,
    "dias_atraso": pl.Int64,
    "cuota_mensual": pl.Float64,
    "sk_sin_garantia": pl.Float64,
    "sk_gar_preferida": pl.Float64,
    "sk_gar_muy_rapida": pl.Float64,
    "sk_gar_autoliquidable": pl.Float64,
    "ingreso_mensual": pl.Float64,
    "deuda_total_sistema": pl.Float64,
    "num_entidades": pl.Int64,
    "ratio_cuota_ingreso": pl.Float64,
    "nuevos_creditos_mes": pl.Int64,
    "fue_reprogramado": pl.Int64,
    "categoria": pl.String,
    "provision_requerida": pl.Float64,
    "provision_constituida": pl.Float64,
}
_SNAPSHOT_COLUMNS = tuple(_SNAPSHOT_SCHEMA)
