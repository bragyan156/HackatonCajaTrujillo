"""Inputs of the arrears model: one row = one credit, issued at month ``t``, ``h`` months ahead.

Everything comes from month ``t`` or earlier, except the climate forecast, which is the
probability the rain forecast gives *at* ``t`` for the months ``t + 1 .. t + h``.
The target is the arrears bucket of month ``t + h``.
"""

MAX_WINDOW = 6

CATEGORICAL_FEATURES: tuple[str, ...] = (
    "tipo_credito",
    "tipo_persona",
    "fuente_ingreso",
    "rubro_actividad",
    "tipo_local",
)
NUMERIC_FEATURES: tuple[str, ...] = (
    "horizonte",
    "num_trabajadores",
    "antiguedad_negocio_meses",
    "antiguedad_cliente_meses",
    "saldo_capital_log",
    "cuota_mensual_log",
    "avance_pago",
    "garantia_cubierta_pct",
    "dias_atraso",
    "tramo_actual",
    "dias_atraso_max_6m",
    "meses_con_atraso_12m",
    "var_dias_atraso_1m",
    "ingreso_mensual_log",
    "var_ingreso_pct",
    "var_ingreso_3m_pct",
    "ratio_cuota_ingreso",
    "num_entidades",
    "deuda_total_log",
    "var_deuda_6m_pct",
    "creditos_nuevos_3m",
    "sobreendeudado",
    "fue_reprogramado",
    "emergencia_zona",
    "emergencias_zona_6m",
    "clima_prob_mes",
    "clima_prob_max_ventana",
    "clima_prob_alguna_ventana",
    "clima_meses_alerta_ventana",
)
ARREARS_FEATURES: tuple[str, ...] = (*CATEGORICAL_FEATURES, *NUMERIC_FEATURES)
TARGET = "tramo_objetivo"

# Features grouped for the importance report (permuting a group shows its whole effect).
FEATURE_GROUPS: dict[str, tuple[str, ...]] = {
    "clima pronosticado": (
        "clima_prob_mes",
        "clima_prob_max_ventana",
        "clima_prob_alguna_ventana",
        "clima_meses_alerta_ventana",
    ),
    "clima observado": ("emergencia_zona", "emergencias_zona_6m"),
    "atraso actual e historial": (
        "dias_atraso",
        "tramo_actual",
        "dias_atraso_max_6m",
        "meses_con_atraso_12m",
        "var_dias_atraso_1m",
    ),
    "ingresos": ("ingreso_mensual_log", "var_ingreso_pct", "var_ingreso_3m_pct"),
    "endeudamiento": (
        "ratio_cuota_ingreso",
        "num_entidades",
        "deuda_total_log",
        "var_deuda_6m_pct",
        "creditos_nuevos_3m",
        "sobreendeudado",
    ),
    "rubro y actividad": ("rubro_actividad", "fuente_ingreso", "tipo_persona"),
    "negocio": ("tipo_local", "num_trabajadores", "antiguedad_negocio_meses"),
    "crédito": (
        "tipo_credito",
        "saldo_capital_log",
        "cuota_mensual_log",
        "avance_pago",
        "garantia_cubierta_pct",
        "fue_reprogramado",
        "antiguedad_cliente_meses",
    ),
    "horizonte": ("horizonte",),
}

FEATURE_DESCRIPTIONS: dict[str, str] = {
    "horizonte": "Meses hacia adelante que se pronostican (1 a 6)",
    "tipo_credito": "Tipo de crédito SBS",
    "tipo_persona": "Persona natural con negocio, dependiente o empresa",
    "fuente_ingreso": "De dónde viene el ingreso principal",
    "rubro_actividad": "A qué se dedica (bodega, arroz, transporte...)",
    "tipo_local": "Local propio, alquilado, puesto de mercado, ambulante o sin local",
    "num_trabajadores": "Personas que trabajan en el negocio",
    "antiguedad_negocio_meses": "Meses desde que inició su actividad",
    "antiguedad_cliente_meses": "Meses como cliente de la Caja",
    "saldo_capital_log": "log(1 + saldo capital)",
    "cuota_mensual_log": "log(1 + cuota mensual del crédito)",
    "avance_pago": "1 - saldo / monto desembolsado",
    "garantia_cubierta_pct": "Parte del saldo cubierta por alguna garantía",
    "dias_atraso": "Días de atraso al cierre del mes",
    "tramo_actual": "Tramo de atraso actual (0 a 6)",
    "dias_atraso_max_6m": "Máximo atraso de los últimos 6 meses",
    "meses_con_atraso_12m": "Meses con más de 8 días de atraso en los últimos 12",
    "var_dias_atraso_1m": "Días de atraso de este mes menos los del mes anterior",
    "ingreso_mensual_log": "log(1 + ingreso del mes)",
    "var_ingreso_pct": "Ingreso del mes / promedio de los 6 anteriores - 1",
    "var_ingreso_3m_pct": "Promedio de 3 meses / promedio de los 6 anteriores - 1",
    "ratio_cuota_ingreso": "Cuotas de todas sus deudas / ingreso",
    "num_entidades": "Entidades financieras con las que tiene deuda",
    "deuda_total_log": "log(1 + deuda total en el sistema)",
    "var_deuda_6m_pct": "Crecimiento de la deuda total en 6 meses",
    "creditos_nuevos_3m": "Créditos nuevos (en cualquier entidad) en los últimos 3 meses",
    "sobreendeudado": "1 si cuota/ingreso > 0.5 o (>= 4 entidades y >= 2 créditos nuevos en 3m)",
    "fue_reprogramado": "1 si el crédito fue reprogramado",
    "emergencia_zona": "1 si hubo emergencia por lluvias en su distrito este mes (INDECI)",
    "emergencias_zona_6m": "Meses con emergencia en su distrito en los últimos 6",
    "clima_prob_mes": "Probabilidad pronosticada de emergencia en el mes t + h",
    "clima_prob_max_ventana": "Máxima probabilidad pronosticada entre t + 1 y t + h",
    "clima_prob_alguna_ventana": "Probabilidad de al menos una emergencia entre t + 1 y t + h",
    "clima_meses_alerta_ventana": "Meses en alerta (alto o crítico) entre t + 1 y t + h",
}

OVER_INDEBTED_RATIO = 0.5


def over_indebted(payment_to_income: float, entities: int, new_credits_3m: int) -> bool:
    """Sobreendeudamiento: debt service above half the income, or borrowing from many
    institutions while still taking new loans."""
    return payment_to_income > OVER_INDEBTED_RATIO or (entities >= 4 and new_credits_3m >= 2)
