"""The raw-data catalog: every public file the risk dataset is built from.

INDECI is MANUAL: datosabiertos.gob.pe sits behind a WAF that blocks programmatic
downloads (HTTP 418). It is not bypassed; a person downloads the files in a browser and
drops them in the inbox (docs/raw-data/MANUAL.md).
"""

from core.modules.raw_ingestion.domain.entities import FetchKind, RawFormat, RawSourceSpec

_INDECI_LICENSE = "Plataforma Nacional de Datos Abiertos (INDECI); ver ficha del dataset"
_CENEPRED_LICENSE = "SIGRID - CENEPRED, informacion publica; citar la fuente"
_DATOS_ABIERTOS = "https://www.datosabiertos.gob.pe/sites/default/files"
_SIGRID = "https://sigrid.cenepred.gob.pe/sigridv3/storage"
_HDX_COD_AB = "https://data.humdata.org/api/3/action/package_show?id=cod-ab-per"

DEFAULT_CATALOG: tuple[RawSourceSpec, ...] = (
    RawSourceSpec(
        key="indeci_emergencias_2003_2025",
        agency="indeci",
        title="Emergencias 2003-2025 por distrito (SINPAD)",
        kind=FetchKind.MANUAL,
        url=f"{_DATOS_ABIERTOS}/BD_2003-2025_EMERGENCIAS.csv",
        file_name="BD_2003-2025_EMERGENCIAS.csv",
        license=_INDECI_LICENSE,
        format=RawFormat.CSV_SEMICOLON,
        expected_columns=("AÑO", "MES", "COD. DISTRITO", "PELIGRO", "TIPO DE PELIGRO"),
    ),
    RawSourceSpec(
        key="indeci_emergencias_2026_s1",
        agency="indeci",
        title="Emergencias 2026, primer semestre",
        kind=FetchKind.MANUAL,
        url=f"{_DATOS_ABIERTOS}/BD_2026_Semestre_I.csv",
        file_name="BD_2026_Semestre_I.csv",
        license=_INDECI_LICENSE,
        format=RawFormat.CSV_SEMICOLON,
        expected_columns=("AÑO", "MES", "COD_UBIGEO", "PELIGRO", "TIPO DE PELIGRO"),
    ),
    RawSourceSpec(
        key="indeci_diccionario",
        agency="indeci",
        title="Diccionario de datos de emergencias",
        kind=FetchKind.MANUAL,
        url=f"{_DATOS_ABIERTOS}/Diccionario%20de%20datos_9.xlsx",
        file_name="Diccionario de datos_9.xlsx",
        license=_INDECI_LICENSE,
    ),
    RawSourceSpec(
        key="enfen_icen",
        agency="enfen",
        title="Indice Costero El Nino (ICEN) mensual desde 1950",
        kind=FetchKind.DIRECT,
        url="http://met.igp.gob.pe/datos/ICEN.txt",
        file_name="ICEN.txt",
        license="ENFEN (alojado por el IGP); citar ENFEN (2024)",
        format=RawFormat.ICEN_TXT,
    ),
    RawSourceSpec(
        key="senamhi_piscop_mensual",
        agency="senamhi",
        title="Lluvia PISCOp v3.0 mensual, grilla 0.1 grados, 1981-2025 (NetCDF)",
        kind=FetchKind.FIGSHARE,
        url="https://api.figshare.com/v2/articles/32411886",
        file_name="PISCOp_m.nc",
        license="SENAMHI via Figshare doi:10.6084/m9.figshare.32411886; licencia no declarada",
    ),
    RawSourceSpec(
        key="cenepred_escenario_nino_lluvias",
        agency="cenepred",
        title="Escenario de inundaciones y movimientos en masa por El Nino",
        kind=FetchKind.DIRECT,
        url=f"{_SIGRID}/escenario_climatico_llu/13_excel.zip",
        file_name="13_excel.zip",
        license=_CENEPRED_LICENSE,
    ),
    RawSourceSpec(
        key="cenepred_escenario_lluvias_verano_2027",
        agency="cenepred",
        title="Escenario de riesgo por lluvias, verano 2027",
        kind=FetchKind.DIRECT,
        url=f"{_SIGRID}/escenario_trimestral/96_tabla.zip",
        file_name="96_tabla.zip",
        license=_CENEPRED_LICENSE,
    ),
    RawSourceSpec(
        key="cenepred_escenario_deficit_hidrico",
        agency="cenepred",
        title="Escenario de deficit hidrico 2026-27",
        kind=FetchKind.DIRECT,
        url=f"{_SIGRID}/escenario_sequia/9_excel.zip",
        file_name="9_excel.zip",
        license=_CENEPRED_LICENSE,
    ),
    RawSourceSpec(
        key="hdx_limites_administrativos_shp",
        agency="hdx",
        title="Limites administrativos del Peru (IGN), shapefile",
        kind=FetchKind.HDX,
        url=_HDX_COD_AB,
        file_name="per_admin_boundaries.shp.zip",
        license="CC BY-IGO (IGN via HDX)",
    ),
    RawSourceSpec(
        key="hdx_limites_administrativos_tabla",
        agency="hdx",
        title="Limites administrativos del Peru (IGN), tabla de codigos y nombres",
        kind=FetchKind.HDX,
        url=_HDX_COD_AB,
        file_name="per_admin_boundaries.xlsx",
        license="CC BY-IGO (IGN via HDX)",
    ),
)
