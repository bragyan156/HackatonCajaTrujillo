"""Readers for each raw source. They only read; raw files (and ZIPs) are never modified."""

import io
import re
import zipfile
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path

import polars as pl
import shapefile
from shapely.geometry import shape
from shapely.geometry.base import BaseGeometry

from core.modules.risk_dataset.domain.errors import UnexpectedRawLayoutError
from core.modules.risk_dataset.domain.rules import (
    MONTHS,
    level_to_ordinal,
    normalize_text,
    normalize_ubigeo,
)

# ---------------------------------------------------------------------------------------
# helpers


def _map_unique(frame: pl.DataFrame, column: str, fn: Callable[[str | None], object]) -> pl.Expr:
    """Apply a Python function once per distinct value (fast on 100k+ rows)."""
    uniques = frame.get_column(column).unique().to_list()
    mapping = {value: fn(value) for value in uniques if value is not None}
    return pl.col(column).replace_strict(mapping, default=None)


def _to_float(column: str) -> pl.Expr:
    return (
        pl.col(column)
        .cast(pl.Utf8)
        .str.strip_chars()
        .str.replace_all(",", "")
        .cast(pl.Float64, strict=False)
    )


def _zip_member(zip_path: str, predicate: Callable[[str], bool]) -> bytes:
    with zipfile.ZipFile(zip_path) as archive:
        for name in archive.namelist():
            if predicate(normalize_text(name)):
                return archive.read(name)
    raise UnexpectedRawLayoutError(f"No encuentro el archivo esperado dentro de {zip_path}")


# ---------------------------------------------------------------------------------------
# INDECI


def read_emergencies(path: str) -> pl.DataFrame:
    """One row per emergency: ubigeo, anio, mes, peligro, region (all cleaned)."""
    raw = pl.read_csv(
        path,
        separator=";",
        encoding="latin1",
        infer_schema=False,
        truncate_ragged_lines=True,
    )
    raw = raw.rename({c: normalize_text(c) for c in raw.columns})
    district_col = next((c for c in ("COD. DISTRITO", "COD_UBIGEO") if c in raw.columns), None)
    needed = ["ANO", "MES", "PELIGRO", "REGION NATURAL"]
    if district_col is None or any(c not in raw.columns for c in needed):
        raise UnexpectedRawLayoutError(f"INDECI: columnas inesperadas {raw.columns[:12]}")
    months = {name: number for name, number in MONTHS.items()}
    return raw.select(
        _map_unique(raw, district_col, normalize_ubigeo).alias("ubigeo"),
        pl.col("ANO").str.strip_chars().cast(pl.Int32, strict=False).alias("anio"),
        pl.col("MES")
        .str.strip_chars()
        .str.to_uppercase()
        .replace_strict(months, default=None)
        .cast(pl.Int32)
        .alias("mes"),
        _map_unique(raw, "PELIGRO", normalize_text).alias("peligro"),
        _map_unique(raw, "REGION NATURAL", normalize_text).alias("region"),
    ).drop_nulls(["ubigeo", "anio", "mes"])


# ---------------------------------------------------------------------------------------
# ENFEN


def read_icen(path: str) -> pl.DataFrame:
    """anio, mes, icen. Lines starting with '%' are comments."""
    rows = []
    for line in Path(path).read_text(encoding="utf-8", errors="replace").splitlines():
        if not line.strip() or line.lstrip().startswith("%"):
            continue
        year, month, value = line.split()
        rows.append((int(year), int(month), float(value)))
    return pl.DataFrame(
        rows, schema={"anio": pl.Int32, "mes": pl.Int32, "icen": pl.Float64}, orient="row"
    )


# ---------------------------------------------------------------------------------------
# HDX district polygons


@dataclass(frozen=True, slots=True)
class District:
    ubigeo: str
    departamento: str
    provincia: str
    distrito: str
    geometry: BaseGeometry
    center_lat: float | None
    center_lon: float | None


def read_districts(shp_zip: str) -> list[District]:
    with zipfile.ZipFile(shp_zip) as archive:
        names = {Path(n).name.lower(): n for n in archive.namelist()}
        parts = {}
        for ext in ("shp", "shx", "dbf"):
            member = names.get(f"per_admin3.{ext}")
            if member is None:
                raise UnexpectedRawLayoutError(f"HDX: falta per_admin3.{ext} en {shp_zip}")
            parts[ext] = io.BytesIO(archive.read(member))
    reader = shapefile.Reader(
        shp=parts["shp"], shx=parts["shx"], dbf=parts["dbf"], encoding="utf-8"
    )
    districts = []
    for shape_record in reader.iterShapeRecords():
        record = shape_record.record.as_dict()
        ubigeo = normalize_ubigeo(record.get("adm3_pcode"))
        if ubigeo is None:
            continue
        districts.append(
            District(
                ubigeo=ubigeo,
                departamento=normalize_text(record.get("adm1_name")),
                provincia=normalize_text(record.get("adm2_name")),
                distrito=normalize_text(record.get("adm3_name")),
                geometry=shape(shape_record.shape.__geo_interface__),
                center_lat=record.get("center_lat"),
                center_lon=record.get("center_lon"),
            )
        )
    return districts


# ---------------------------------------------------------------------------------------
# CENEPRED (13_excel.zip: escenario El Nino; 9_excel.zip: deficit hidrico)


def _cenepred_table(data: bytes, label: str, columns: dict[str, tuple[int, str]]) -> pl.DataFrame:
    """Tables with a 3-row header. Columns are taken by position, after checking the label."""
    sheet = pl.read_excel(io.BytesIO(data), sheet_id=1, has_header=False, infer_schema_length=0)
    header = sheet.head(3)
    for name, (position, keyword) in columns.items():
        labels = " | ".join(
            normalize_text(v) for v in header.get_column(sheet.columns[position]).to_list() if v
        )
        if keyword not in labels:
            raise UnexpectedRawLayoutError(
                f"CENEPRED {label}: la columna {position} ({name}) deberia decir '{keyword}', "
                f"dice '{labels}'"
            )
    first = sheet.columns[0]
    body = sheet.filter(pl.col(first).str.strip_chars().str.contains(r"^\d{5,6}$"))
    return body.select(
        pl.col(first).str.strip_chars().str.zfill(6).alias("ubigeo"),
        *[pl.col(sheet.columns[pos]).alias(name) for name, (pos, _) in columns.items()],
    )


_INUND_COLUMNS = {
    "departamento": (1, "DEPARTAMENTO"),
    "provincia": (2, "PROVINCIA"),
    "distrito": (3, "DISTRITO"),
    "area_km2": (4, "AREA"),
    "inund_susc_valor": (5, "VALOR SEGUN AREAS"),
    "inund_puntos_criticos": (6, "PUNTOS CRITICOS"),
    "inund_zonas_criticas": (7, "ZONAS CRITICAS"),
    "inund_susc_nivel": (8, "NIVEL DE SUSCEPTIBILIDAD"),
    "pobreza_monetaria": (9, "POBREZA MONETARIA"),
    "inund_vuln_nivel": (16, "NIVEL"),
    "inund_riesgo_valor": (17, "VALOR DEL RIESGO"),
    "inund_riesgo_nivel": (18, "NIVEL DEL RIESGO"),
    "poblacion": (19, "POBLACION"),
    "viviendas": (20, "VIVIENDAS"),
    "eess_total": (21, "ESTABLECIMIENTOS DE SALUD"),
    "iiee_total": (22, "INSTITUCIONES EDUCATIVAS"),
    "vias_km": (23, "VIAS"),
    "sup_agricola_ha": (24, "SUPERFICIE AGRICOLA"),
}
_MM_COLUMNS = {
    "mm_susc_valor": (5, "VALOR SEGUN AREAS"),
    "mm_zonas_criticas": (6, "ZONAS CRITICAS"),
    "mm_inventario_peligros": (7, "INVENTARIO"),
    "mm_susc_nivel": (8, "NIVEL DE SUSCEPTIBILIDAD"),
    "mm_vuln_valor": (16, "VALOR"),
    "mm_vuln_nivel": (17, "NIVEL"),
    "mm_riesgo_valor": (18, "VALOR DEL RIESGO"),
    "mm_riesgo_nivel": (19, "NIVEL DEL RIESGO"),
}
_LEVEL_COLUMNS = {
    "inund_susc_nivel",
    "inund_vuln_nivel",
    "inund_riesgo_nivel",
    "mm_susc_nivel",
    "mm_vuln_nivel",
    "mm_riesgo_nivel",
}
_TEXT_COLUMNS = {"departamento", "provincia", "distrito"}


def _typed(frame: pl.DataFrame) -> pl.DataFrame:
    exprs = []
    for name in frame.columns:
        if name == "ubigeo":
            exprs.append(pl.col(name))
        elif name in _TEXT_COLUMNS:
            exprs.append(_map_unique(frame, name, normalize_text).alias(name))
        elif name in _LEVEL_COLUMNS:
            exprs.append(_map_unique(frame, name, level_to_ordinal).cast(pl.Float64).alias(name))
        else:
            exprs.append(_to_float(name).alias(name))
    return frame.select(exprs)


def read_exposure(nino_zip: str, deficit_zip: str) -> pl.DataFrame:
    """One row per district with CENEPRED risk, exposure and socioeconomic columns."""
    inund = _cenepred_table(
        _zip_member(nino_zip, lambda n: "TABLA 1_NIVEL RIESGO" in n and n.endswith(".XLSX")),
        "inundacion",
        _INUND_COLUMNS,
    )
    mm = _cenepred_table(
        _zip_member(nino_zip, lambda n: "TABLA2_NIVEL DE RIESGO" in n and n.endswith(".XLSX")),
        "movimientos en masa",
        _MM_COLUMNS,
    )
    deficit = read_deficit(_zip_member(deficit_zip, lambda n: n.endswith(".XLSX")))
    exposure = (
        _typed(inund)
        .join(_typed(mm), on="ubigeo", how="left")
        .join(deficit, on="ubigeo", how="left")
        .unique("ubigeo", keep="first")
    )
    return exposure.with_columns((pl.col("poblacion") / pl.col("area_km2")).alias("densidad_pob"))


def read_deficit(data: bytes) -> pl.DataFrame:
    sheets = pl.read_excel(io.BytesIO(data), sheet_id=0, infer_schema_length=0)
    sheet = next(
        (frame for name, frame in sheets.items() if normalize_text(name).startswith("DISTR")),
        None,
    )
    if sheet is None:
        raise UnexpectedRawLayoutError("CENEPRED deficit hidrico: no hay hoja de distritos")
    names = {normalize_text(c): c for c in sheet.columns}

    def find(keyword: str) -> str:
        match = next((orig for norm, orig in names.items() if keyword in norm), None)
        if match is None:
            raise UnexpectedRawLayoutError(f"CENEPRED deficit hidrico: falta '{keyword}'")
        return match

    ubigeo, desn, nbi = find("UBIGEO"), find("DESNUTRICION"), find("POBREZA SEGUN NBI")
    return (
        sheet.select(
            pl.col(ubigeo).str.strip_chars().str.zfill(6).alias("ubigeo"),
            _to_float(desn).alias("desnutricion_cronica"),
            _to_float(nbi).alias("pobreza_nbi"),
        )
        .filter(pl.col("ubigeo").str.contains(r"^\d{6}$"))
        .unique("ubigeo", keep="first")
    )


def read_school_points(nino_zip: str) -> pl.DataFrame:
    """Median latitude, longitude and altitude of each district's schools (CENEPRED IIEE)."""
    data = _zip_member(nino_zip, lambda n: n.endswith("ER_FEN.XLSX"))
    sheet = pl.read_excel(
        io.BytesIO(data), sheet_name="IIEE", has_header=False, infer_schema_length=0
    )
    first = sheet.get_column(sheet.columns[0]).to_list()
    header_row = next((i for i, v in enumerate(first[:10]) if normalize_text(v) == "UBIGEO"), None)
    if header_row is None:
        raise UnexpectedRawLayoutError("CENEPRED IIEE: no encuentro la fila de encabezado")
    labels = [normalize_text(v) for v in sheet.row(header_row)]
    try:
        cols = {
            k: sheet.columns[labels.index(k)] for k in ("UBIGEO", "LATITUD", "LONGITUD", "ALTITUD")
        }
    except ValueError as exc:
        raise UnexpectedRawLayoutError(f"CENEPRED IIEE: columnas {labels}") from exc
    body = sheet.slice(header_row + 1)
    return (
        body.select(
            pl.col(cols["UBIGEO"]).str.strip_chars().str.zfill(6).alias("ubigeo"),
            _to_float(cols["LATITUD"]).alias("lat"),
            _to_float(cols["LONGITUD"]).alias("lon"),
            _to_float(cols["ALTITUD"]).alias("alt"),
        )
        .filter(
            pl.col("ubigeo").str.contains(r"^\d{6}$")
            & pl.col("lat").is_between(-19.0, 0.5)
            & pl.col("lon").is_between(-82.0, -68.0)
        )
        .group_by("ubigeo")
        .agg(
            pl.col("lat").median().alias("iiee_lat"),
            pl.col("lon").median().alias("iiee_lon"),
            pl.col("alt").median().alias("altitud_m"),
        )
    )


_YEARS = re.compile(r"(\d{4})\s+to\s+(\d{4})")


def pisco_years(long_name: str, months: int) -> tuple[int, int]:
    """PISCOp describes its span in ``long_name`` ('... from 1981 to 2025 ...')."""
    match = _YEARS.search(long_name)
    if match is None:
        raise UnexpectedRawLayoutError(f"PISCOp: no se reconoce el periodo en '{long_name}'")
    first, last = int(match.group(1)), int(match.group(2))
    if (last - first + 1) * 12 != months:
        raise UnexpectedRawLayoutError(f"PISCOp: {months} meses no calzan con {first}-{last}")
    return first, last
