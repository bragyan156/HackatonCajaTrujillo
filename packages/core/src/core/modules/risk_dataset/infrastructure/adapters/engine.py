"""Builds ``dataset.parquet`` (district x month) from the raw files, plus its documentation."""

import json
from pathlib import Path

import polars as pl

from core.modules.risk_dataset.domain.entities import BuildReport, RawInputs
from core.modules.risk_dataset.domain.errors import UnexpectedRawLayoutError
from core.modules.risk_dataset.domain.features import (
    FEATURE_COLUMNS,
    FEATURE_DESCRIPTIONS,
    ID_DESCRIPTIONS,
    TARGET_DESCRIPTION,
)
from core.modules.risk_dataset.domain.rules import FIRST_YEAR, ID_COLUMNS, TARGET_COLUMN
from core.modules.risk_dataset.infrastructure.adapters.rainfall import (
    assign_cells,
    district_rainfall,
    read_pisco,
)
from core.modules.risk_dataset.infrastructure.adapters.readers import (
    read_districts,
    read_emergencies,
    read_exposure,
    read_icen,
    read_school_points,
)
from core.modules.risk_dataset.infrastructure.adapters.transforms import (
    add_target_and_history,
    calendar_features,
    enso_features,
    monthly_target,
    panel,
    rain_features,
    region_features,
)

DATASET_FILE = "dataset.parquet"
FEATURES_FILE = "features.json"
README_FILE = "README.md"

# Static district attributes: a missing value is filled with the national median.
_STATIC = [
    c
    for c in FEATURE_COLUMNS
    if not c.startswith(("mes", "lluvia", "icen", "nino", "emerg", "region"))
]


class PolarsRiskDatasetEngine:
    def build(self, inputs: RawInputs, output_dir: str) -> BuildReport:
        notes: list[str] = []
        emergencies = read_emergencies(inputs["indeci_emergencias_2003_2025"])
        exposure = read_exposure(
            inputs["cenepred_escenario_nino_lluvias"],
            inputs["cenepred_escenario_deficit_hidrico"],
        )
        schools = read_school_points(inputs["cenepred_escenario_nino_lluvias"])
        districts = {d.ubigeo: d for d in read_districts(inputs["hdx_limites_administrativos_shp"])}
        grid = read_pisco(inputs["senamhi_piscop_mensual"])

        # Universe: the districts CENEPRED reports on (the current official list).
        ubigeos = sorted(exposure.get_column("ubigeo").to_list())
        school_points = {
            row["ubigeo"]: (row["iiee_lat"], row["iiee_lon"])
            for row in schools.iter_rows(named=True)
        }
        reference: list[tuple[float, float] | None] = []
        for code in ubigeos:
            hdx = districts.get(code)
            if hdx is not None and hdx.center_lat is not None and hdx.center_lon is not None:
                reference.append((float(hdx.center_lat), float(hdx.center_lon)))
            else:
                reference.append(school_points.get(code))
        polygons = [districts[c].geometry if c in districts else None for c in ubigeos]
        assignment = assign_cells(grid, polygons, reference)
        rain_long = district_rainfall(grid, assignment, ubigeos)

        no_polygon = [c for c in ubigeos if c not in districts]
        if no_polygon:
            notes.append(
                f"{len(no_polygon)} distritos sin poligono en HDX (creados despues): su lluvia "
                f"es la de la celda mas cercana a sus colegios ({', '.join(no_polygon)})."
            )
        small = len(assignment.nearest_only) - len(
            [i for i in assignment.nearest_only if ubigeos[i] in no_polygon]
        )
        if small:
            notes.append(
                f"{small} distritos pequenos sin celda de 0.1 grados adentro: se usa la celda "
                "mas cercana a su centro."
            )
        with_rain = set(rain_long.get_column("ubigeo").unique().to_list())
        dropped = [c for c in ubigeos if c not in with_rain]
        if dropped:
            notes.append(f"{len(dropped)} distritos sin lluvia ni ubicacion, excluidos: {dropped}")

        last_emergency_year = emergencies.get_column("anio").max()
        if not isinstance(last_emergency_year, int):
            raise UnexpectedRawLayoutError("INDECI: no hay emergencias con anio valido")
        last_year = min(last_emergency_year, grid.first_year + grid.months // 12 - 1)
        outside = emergencies.filter(
            ~pl.col("ubigeo").is_in(sorted(with_rain))
            & pl.col("anio").is_between(FIRST_YEAR, last_year)
        ).height
        if outside:
            notes.append(
                f"{outside} emergencias con ubigeo fuera de la lista de distritos, ignoradas."
            )

        frame = add_target_and_history(
            panel(with_rain, FIRST_YEAR, last_year), monthly_target(emergencies)
        )
        frame = (
            frame.join(rain_features(rain_long), on=["ubigeo", "anio", "mes"], how="left")
            .join(enso_features(read_icen(inputs["enfen_icen"])), on=["anio", "mes"], how="left")
            .join(exposure, on="ubigeo", how="left")
            .join(schools.select("ubigeo", "altitud_m"), on="ubigeo", how="left")
            .join(region_features(emergencies), on="ubigeo", how="left")
            .join(_locations(ubigeos, reference), on="ubigeo", how="left")
        )
        frame = calendar_features(frame).with_columns(
            pl.col(c).fill_null(0) for c in FEATURE_COLUMNS if c.startswith("region_")
        )
        for column in _STATIC:
            missing = frame.filter(pl.col(column).is_null()).get_column("ubigeo").n_unique()
            if missing:
                median = frame.get_column(column).median()
                frame = frame.with_columns(pl.col(column).fill_null(median))
                notes.append(f"{column}: {missing} distritos sin dato, completado con la mediana.")

        frame = frame.select(
            *ID_COLUMNS,
            TARGET_COLUMN,
            *[pl.col(c).cast(pl.Float64) for c in FEATURE_COLUMNS],
        ).sort("ubigeo", "periodo")
        before = frame.height
        frame = frame.drop_nulls()
        if frame.height < before:
            notes.append(f"{before - frame.height} filas con algun dato faltante, excluidas.")

        out = Path(output_dir)
        out.mkdir(parents=True, exist_ok=True)
        dataset_path = out / DATASET_FILE
        frame.write_parquet(dataset_path, compression="zstd")

        report = _report(frame, out, dataset_path, notes)
        _write_docs(out, report, inputs)
        return report


def _locations(ubigeos: list[str], reference: list[tuple[float, float] | None]) -> pl.DataFrame:
    rows = [(c, p[0], p[1]) for c, p in zip(ubigeos, reference, strict=True) if p is not None]
    return pl.DataFrame(
        rows,
        schema={"ubigeo": pl.Utf8, "latitud": pl.Float64, "longitud": pl.Float64},
        orient="row",
    )


def _report(frame: pl.DataFrame, out: Path, dataset_path: Path, notes: list[str]) -> BuildReport:
    by_split = dict(frame.group_by("split").len().iter_rows())
    return BuildReport(
        output_dir=str(out),
        dataset_path=str(dataset_path),
        rows=frame.height,
        districts=frame.get_column("ubigeo").n_unique(),
        first_period=str(frame.get_column("periodo").min()),
        last_period=str(frame.get_column("periodo").max()),
        positives=int(frame.get_column(TARGET_COLUMN).sum()),
        features=FEATURE_COLUMNS,
        rows_by_split={str(k): int(v) for k, v in by_split.items()},
        notes=tuple(notes),
    )


def _write_docs(out: Path, report: BuildReport, inputs: RawInputs) -> None:
    doc = {
        "target": {"column": TARGET_COLUMN, "description": TARGET_DESCRIPTION},
        "id_columns": ID_DESCRIPTIONS,
        "features": FEATURE_DESCRIPTIONS,
        "rows": report.rows,
        "districts": report.districts,
        "periods": [report.first_period, report.last_period],
        "positives": report.positives,
        "positive_rate": round(report.positive_rate, 4),
        "rows_by_split": report.rows_by_split,
        "raw_inputs": inputs.paths,
        "notes": list(report.notes),
    }
    (out / FEATURES_FILE).write_text(
        json.dumps(doc, indent=2, ensure_ascii=False), encoding="utf-8"
    )
    lines = [
        "# Dataset de riesgo por lluvias, distrito x mes",
        "",
        f"- Archivo: `{DATASET_FILE}` ({report.rows:,} filas, {report.districts} distritos, "
        f"{report.first_period} a {report.last_period})",
        f"- Objetivo: `{TARGET_COLUMN}`: {TARGET_DESCRIPTION}.",
        f"- Positivos: {report.positives:,} ({report.positive_rate:.1%})",
        f"- Particion (`split`): {report.rows_by_split}",
        f"- {len(report.features)} variables numericas; descripcion en `{FEATURES_FILE}`.",
        "- Las columnas de texto (ubigeo, nombres, periodo, split) no son variables del modelo.",
        "- Las variables de historial solo usan meses anteriores (sin fuga de informacion).",
        "",
        "## Notas de limpieza",
        "",
        *[f"- {note}" for note in report.notes],
        "",
    ]
    (out / README_FILE).write_text("\n".join(lines), encoding="utf-8")
