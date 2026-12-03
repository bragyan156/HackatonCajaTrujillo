"""Columns of the training table and what each one means (written to features.json)."""

from core.modules.risk_dataset.domain.rules import TARGET_COLUMN

ID_DESCRIPTIONS: dict[str, str] = {
    "ubigeo": "Codigo de distrito INEI (6 digitos, texto)",
    "departamento": "Departamento",
    "provincia": "Provincia",
    "distrito": "Distrito",
    "periodo": "Mes, 'YYYY-MM'",
    "split": "Particion temporal: train (2003-2019), valid (2020-2022), test (2023-2025)",
}

TARGET_DESCRIPTION = (
    "1 si el distrito tuvo al menos una emergencia por lluvias (lluvia intensa, inundacion, "
    "huayco, deslizamiento, derrumbe de cerro o erosion) registrada por INDECI ese mes; 0 si no"
)

FEATURE_DESCRIPTIONS: dict[str, str] = {
    # calendar
    "mes": "Mes del anio (1-12)",
    "mes_sin": "Componente seno del mes (estacionalidad ciclica)",
    "mes_cos": "Componente coseno del mes (estacionalidad ciclica)",
    # rainfall (SENAMHI PISCOp v3.0, promedio de las celdas de 0.1 grados del distrito)
    "lluvia_mm": "Lluvia total del mes en el distrito (mm)",
    "lluvia_lag1_mm": "Lluvia del mes anterior (mm)",
    "lluvia_3m_mm": "Lluvia acumulada del mes y los dos anteriores (mm)",
    "lluvia_clim_mm": "Lluvia normal de ese mes en el distrito, promedio 1991-2020 (mm)",
    "lluvia_anom_mm": "Lluvia del mes menos la normal (mm)",
    "lluvia_ratio_clim": "Lluvia del mes / (normal + 1)",
    "lluvia_anual_clim_mm": "Lluvia normal anual del distrito, 1991-2020 (mm)",
    # El Nino (ENFEN)
    "icen": "Indice Costero El Nino del mes",
    "icen_lag1": "ICEN del mes anterior",
    "icen_lag2": "ICEN de hace dos meses",
    "icen_3m": "Promedio del ICEN del mes y los dos anteriores",
    "nino_costero": "1 si ICEN >= 0.4 (condicion calida)",
    # history of the district (only months before the current one)
    "emerg_lag1": "1 si hubo emergencia por lluvias el mes anterior",
    "emerg_prev_12m": "Meses con emergencia por lluvias en los 12 meses anteriores",
    "emerg_mismo_mes_hist": "Anios anteriores con emergencia por lluvias en este mismo mes",
    "emerg_hist_tasa": "Proporcion de meses anteriores (desde 2003) con emergencia por lluvias",
    # static: CENEPRED escenario El Nino (inundaciones y movimientos en masa)
    "area_km2": "Area del distrito (km2)",
    "poblacion": "Poblacion del distrito",
    "viviendas": "Viviendas del distrito",
    "densidad_pob": "Habitantes por km2",
    "pobreza_monetaria": "Pobreza monetaria (%)",
    "eess_total": "Establecimientos de salud en el distrito",
    "iiee_total": "Instituciones educativas en el distrito",
    "vias_km": "Vias en el distrito",
    "sup_agricola_ha": "Superficie agricola (ha)",
    "inund_susc_valor": "Inundacion: valor segun areas de susceptibilidad",
    "inund_susc_nivel": "Inundacion: nivel de susceptibilidad (1 muy bajo - 5 muy alto)",
    "inund_puntos_criticos": "Inundacion: puntos criticos (ANA)",
    "inund_zonas_criticas": "Inundacion: zonas criticas",
    "inund_vuln_nivel": "Inundacion: nivel de vulnerabilidad (1-5)",
    "inund_riesgo_valor": "Inundacion: valor del riesgo",
    "inund_riesgo_nivel": "Inundacion: nivel del riesgo (1-5)",
    "mm_susc_valor": "Movimientos en masa: valor segun areas de susceptibilidad",
    "mm_susc_nivel": "Movimientos en masa: nivel de susceptibilidad (1-5)",
    "mm_zonas_criticas": "Movimientos en masa: zonas criticas (INGEMMET)",
    "mm_inventario_peligros": "Movimientos en masa: peligros inventariados",
    "mm_vuln_valor": "Movimientos en masa: valor de vulnerabilidad",
    "mm_vuln_nivel": "Movimientos en masa: nivel de vulnerabilidad (1-5)",
    "mm_riesgo_valor": "Movimientos en masa: valor del riesgo",
    "mm_riesgo_nivel": "Movimientos en masa: nivel del riesgo (1-5)",
    # static: CENEPRED deficit hidrico (socioeconomico)
    "desnutricion_cronica": "Desnutricion cronica infantil (%)",
    "pobreza_nbi": "Pobreza por necesidades basicas insatisfechas (%)",
    # static: geography
    "latitud": "Latitud de referencia del distrito",
    "longitud": "Longitud de referencia del distrito",
    "altitud_m": "Altitud mediana de sus instituciones educativas (m)",
    "region_costa": "1 si INDECI lo registra en la costa",
    "region_sierra": "1 si INDECI lo registra en la sierra",
    "region_selva_alta": "1 si INDECI lo registra en la selva alta",
    "region_selva_baja": "1 si INDECI lo registra en la selva baja",
}

FEATURE_COLUMNS: tuple[str, ...] = tuple(FEATURE_DESCRIPTIONS)

__all__ = [
    "FEATURE_COLUMNS",
    "FEATURE_DESCRIPTIONS",
    "ID_DESCRIPTIONS",
    "TARGET_COLUMN",
    "TARGET_DESCRIPTION",
]
