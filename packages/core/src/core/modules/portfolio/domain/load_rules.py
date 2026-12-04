"""Rules that turn the synthetic portfolio (parquet) into rows of the CAUCE schema.

The portfolio generator and the database schema were designed apart, so the portfolio lacks
some columns the schema requires. Every value derived here (instead of read) is marked
"derived" and explained, so the loaded data never looks more real than it is.
"""

from dataclasses import dataclass, field
from datetime import date
from uuid import NAMESPACE_URL, UUID, uuid5

_NAMESPACE = uuid5(NAMESPACE_URL, "cauce:cartera-sintetica")

# Parents first: every foreign key points to a table loaded before it.
LOAD_ORDER = (
    "distritos",
    "catalogo_rubros",
    "agencias",
    "asesores",
    "clientes",
    "creditos",
    "historial_pagos_mensual",
    "endeudamiento_externo",
    "evaluaciones_riesgo",
    "clima_distrito_mensual",
    "pronostico_provision_corrida",
    "pronostico_provision_credito",
    "pronostico_provision_zona",
    "pronostico_provision_zona_mes",
)

SECTORES = frozenset(
    {"agricultura", "comercio", "transporte", "servicios", "manufactura", "construccion"}
)

TIPO_PERSONA = {
    "natural_con_negocio": "natural_con_negocio",
    "dependiente": "natural_dependiente",
    "empresa": "juridica",
}

FUENTE_INGRESO = {
    "negocio_propio": "negocio_propio",
    "empleo_privado": "dependiente_privado",
    "empleo_publico": "dependiente_publico",
    "oficio_independiente": "oficio_independiente",
}

CALIFICACION_SBS = {
    "Normal": "normal",
    "CPP": "cpp",
    "Deficiente": "deficiente",
    "Dudoso": "dudoso",
    "Pérdida": "perdida",
}

# Climate state of the forecast -> the 4 colors of the schema.
NIVEL_RIESGO = {"critico": "rojo", "alto": "naranja", "medio": "amarillo", "bajo": "verde"}

# Days past due in the last month from which a loan that left the portfolio was written off.
DIAS_CASTIGO = 365
# Days past due up to which a loan still in the portfolio is current (SBS retail: 30).
DIAS_VIGENTE = 30


@dataclass(frozen=True)
class Rubro:
    """A catalog code. ``nuevo`` rubros do not exist in the schema seed and are added."""

    codigo: str
    nuevo: bool = False
    sector: str = ""
    # (lluvia/inundación, bloqueo de vías, sequía), 1 low .. 5 high.
    sensibilidad: tuple[int, int, int] = (0, 0, 0)


def _nuevo(codigo: str, sector: str, sensibilidad: tuple[int, int, int]) -> Rubro:
    return Rubro(codigo, nuevo=True, sector=sector, sensibilidad=sensibilidad)


# Portfolio rubro -> catalog code. New rubros take their sensitivity from the portfolio
# README (agro, fishing and cargo transport high; retail, textile and public jobs low).
# Fishing has no sector of its own in the schema: it goes under 'agricultura' (primary).
RUBROS: dict[str, Rubro] = {
    "bodega y abarrotes": Rubro("bodega_abarrotes"),
    "calzado y cuero": _nuevo("calzado_cuero", "manufactura", (2, 2, 1)),
    "comercio ambulatorio": Rubro("venta_ambulatoria"),
    "comercio en mercado": Rubro("puesto_mercado"),
    "confección textil": Rubro("confeccion_textil"),
    "construcción y acabados": Rubro("construccion_obras"),
    "crianza de animales": Rubro("crianza_animales"),
    "cultivo de arroz": Rubro("cultivo_arroz"),
    "cultivo de caña de azúcar": _nuevo("cultivo_cana", "agricultura", (4, 3, 4)),
    "cultivo de hortalizas y frutas": _nuevo("cultivo_hortalizas", "agricultura", (5, 4, 4)),
    "empleo privado en agroindustria": Rubro("asalariado_agroindustria"),
    "empleo privado en comercio y servicios": Rubro("asalariado_privado"),
    "empleo público (educación, salud, administración)": Rubro("asalariado_publico"),
    "ferretería y materiales": _nuevo("ferreteria", "comercio", (2, 3, 1)),
    "pesca artesanal": _nuevo("pesca_artesanal", "agricultura", (5, 3, 1)),
    "restaurante y venta de comida": Rubro("restaurante"),
    "talleres y servicios técnicos": Rubro("taller_mecanico"),
    "transporte de carga": Rubro("transporte_carga"),
    "transporte de pasajeros": Rubro("transporte_pasajeros"),
}

# The way back, for readers that must show the portfolio's own words.
TIPO_PERSONA_ORIGEN = {schema: source for source, schema in TIPO_PERSONA.items()}
RUBRO_ORIGEN = {rubro.codigo: source for source, rubro in RUBROS.items()}

_SEGMENTO_CREDITO = {
    "microempresa": "microempresa",
    "pequena_empresa": "pequena_empresa",
    "mediana_empresa": "pequena_empresa",
    "consumo_no_revolvente": "consumo",
    "consumo_revolvente": "consumo",
    "hipotecario": "consumo",
}
_SEGMENTO_PERSONA = {
    "natural_con_negocio": "microempresa",
    "juridica": "pequena_empresa",
    "natural_dependiente": "consumo",
}
_PRODUCTO = {
    "microempresa": "capital_trabajo",
    "pequena_empresa": "capital_trabajo",
    "mediana_empresa": "capital_trabajo",
    "consumo_no_revolvente": "personal",
    "consumo_revolvente": "personal",
    "hipotecario": "activo_fijo",
}


def stable_id(kind: str, code: str) -> UUID:
    """The same UUID for the same portfolio code on every run, so loading is re-runnable."""
    return uuid5(_NAMESPACE, f"{kind}:{code}")


def segmento(tipo_credito: str | None, tipo_persona: str) -> str:
    """Derived: from the client's main credit, or from the person type without credits."""
    if tipo_credito is None:
        return _SEGMENTO_PERSONA[tipo_persona]
    return _SEGMENTO_CREDITO[tipo_credito]


def producto(tipo_credito: str) -> str:
    """Derived: business credits fund working capital, mortgages fixed assets."""
    return _PRODUCTO[tipo_credito]


def garantia(preferida: float, muy_rapida: float, autoliquidable: float) -> tuple[str, float]:
    """The schema keeps one guarantee type: the largest amount, valued at the sum of all."""
    amounts = {
        "preferida": preferida,
        "muy_rapida_realizacion": muy_rapida,
        "autoliquidable": autoliquidable,
    }
    total = round(sum(amounts.values()), 2)
    if total <= 0:
        return "sin_garantia", 0.0
    return max(amounts, key=lambda k: amounts[k]), total


def primer_dia(periodo: str) -> date:
    year, month = periodo.split("-")
    return date(int(year), int(month), 1)


def sumar_meses(periodo: str, meses: int) -> date:
    start = primer_dia(periodo)
    index = start.year * 12 + start.month - 1 + meses
    return date(index // 12, index % 12 + 1, 1)


def meses_entre(desde: str, hasta: str) -> int:
    a, b = primer_dia(desde), primer_dia(hasta)
    return max(0, (b.year - a.year) * 12 + b.month - a.month)


def estado_credito(ultimo_periodo: str, corte: str, dias_atraso: int) -> str:
    """Derived: loans still in the last month are current or overdue; the rest were paid off
    or, when they left with long arrears, written off."""
    if ultimo_periodo >= corte:
        return "vigente" if dias_atraso <= DIAS_VIGENTE else "vencido"
    return "castigado" if dias_atraso >= DIAS_CASTIGO else "cancelado"


def monto_pagado(cuota: float, dias_atraso: int, dias_previos: int) -> float:
    """Derived from the change in days past due: up to date or catching up paid the whole
    installment; a month more of arrears paid nothing; anything else paid half."""
    if dias_atraso == 0 or dias_atraso < dias_previos:
        return round(cuota, 2)
    if dias_atraso >= dias_previos + 28:
        return 0.0
    return round(cuota / 2, 2)


@dataclass(frozen=True)
class CarteraRows:
    """Rows per table, in ``LOAD_ORDER``, ready to upsert."""

    corte: str
    tablas: dict[str, list[dict[str, object]]] = field(default_factory=dict)


@dataclass(frozen=True)
class CarteraLoadSummary:
    corte: str
    filas: dict[str, int]
    confirmado: bool
