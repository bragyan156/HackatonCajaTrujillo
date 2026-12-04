from datetime import UTC, datetime
from pathlib import Path

import h5py
import numpy as np
import polars as pl
import pytest
from shapely.geometry import box

from core.modules.raw_ingestion import AcquisitionMethod, CsvManifest, RawFileRecord
from core.modules.risk_dataset import (
    FEATURE_COLUMNS,
    REQUIRED_RAW_SOURCES,
    TARGET_COLUMN,
    BuildReport,
    MissingRawInputError,
    RawInputs,
    RiskDatasetService,
    UnexpectedRawLayoutError,
)
from core.modules.risk_dataset.domain.features import FEATURE_DESCRIPTIONS
from core.modules.risk_dataset.domain.rules import (
    is_rain_hazard,
    level_to_ordinal,
    normalize_ubigeo,
    parse_month,
    split_for_year,
)
from core.modules.risk_dataset.infrastructure.adapters.rainfall import (
    RainGrid,
    assign_cells,
    district_rainfall,
    read_pisco,
)
from core.modules.risk_dataset.infrastructure.adapters.readers import (
    pisco_years,
    read_emergencies,
    read_icen,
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
from core.testing import FixedClock

# --- domain rules -----------------------------------------------------------------------


def test_rain_hazards_are_matched_without_accents_or_case() -> None:
    assert is_rain_hazard("Inundación")
    assert is_rain_hazard(" huayco ")
    assert not is_rain_hazard("INCENDIO URB. E INDUST.")
    assert not is_rain_hazard("SISMO")
    assert not is_rain_hazard(None)


@pytest.mark.parametrize(
    ("value", "expected"),
    [
        ("FEBRERO", 2),
        ("Setiembre", 9),
        ("SEPTIEMBRE", 9),
        ("12", 12),
        (3, 3),
        ("13", None),
        ("x", None),
    ],
)
def test_parse_month(value: str | int, expected: int | None) -> None:
    assert parse_month(value) == expected


def test_levels_and_ubigeo_normalization() -> None:
    assert [level_to_ordinal(v) for v in ("Muy bajo", "Bajo", "Media", "Alta", "MUY ALTO")] == [
        1,
        2,
        3,
        4,
        5,
    ]
    assert level_to_ordinal("") is None
    assert normalize_ubigeo("10101") == "010101"
    assert normalize_ubigeo("PE150101") == "150101"
    assert normalize_ubigeo("abc") is None


def test_split_is_temporal() -> None:
    assert [split_for_year(y) for y in (2003, 2019, 2020, 2022, 2023, 2025)] == [
        "train",
        "train",
        "valid",
        "valid",
        "test",
        "test",
    ]


def test_every_feature_is_documented() -> None:
    assert set(FEATURE_COLUMNS) == set(FEATURE_DESCRIPTIONS)
    assert TARGET_COLUMN not in FEATURE_COLUMNS


# --- readers ----------------------------------------------------------------------------


def test_read_emergencies_cleans_codes_months_and_hazards(tmp_path: Path) -> None:
    csv = (
        "CODIGO;AÑO;MES;COD. DISTRITO;PELIGRO;REGIÓN NATURAL\n"
        "1;2003;FEBRERO;10101;Inundación;SIERRA\n"
        "2;2003;SETIEMBRE;150101;SISMO;COSTA\n"
        "3;2003;NOPE;150101;SISMO;COSTA\n"
    )
    path = tmp_path / "indeci.csv"
    path.write_bytes(csv.encode("cp1252"))

    frame = read_emergencies(str(path))

    assert frame.rows() == [
        ("010101", 2003, 2, "INUNDACION", "SIERRA"),
        ("150101", 2003, 9, "SISMO", "COSTA"),
    ]


def test_read_emergencies_rejects_unknown_layout(tmp_path: Path) -> None:
    path = tmp_path / "x.csv"
    path.write_text("A;B\n1;2\n", encoding="utf-8")
    with pytest.raises(UnexpectedRawLayoutError):
        read_emergencies(str(path))


def test_read_icen_skips_comments(tmp_path: Path) -> None:
    path = tmp_path / "ICEN.txt"
    path.write_text("% ICEN\n% yy mm ICEN\n1950   1   -0.75\n1950   2   0.50\n", encoding="utf-8")
    assert read_icen(str(path)).rows() == [(1950, 1, -0.75), (1950, 2, 0.5)]


def test_pisco_years_must_match_the_number_of_months() -> None:
    assert pisco_years("PISCOp_v3.0: rainfall for Peru from 1981 to 2025 (x)", 540) == (1981, 2025)
    with pytest.raises(UnexpectedRawLayoutError):
        pisco_years("from 1981 to 2025", 12)


def test_read_pisco_masks_fill_values(tmp_path: Path) -> None:
    path = tmp_path / "p.nc"
    values = np.ones((24, 2, 3), dtype=np.float32)
    values[:, 0, 0] = -1.175494e38
    with h5py.File(path, "w") as nc:
        nc["latitude"] = np.array([-1.0, -2.0])
        nc["longitude"] = np.array([-75.0, -74.0, -73.0])
        var = nc.create_dataset("precipitation", data=values)
        var.attrs["long_name"] = b"rainfall from 2000 to 2001"

    grid = read_pisco(str(path))

    assert grid.first_year == 2000 and grid.months == 24
    assert np.isnan(grid.values[0, 0, 0]) and grid.values[0, 1, 1] == 1.0


# --- rainfall aggregation ---------------------------------------------------------------


def make_grid() -> RainGrid:
    # 2 x 4 cells centered at lat -1/-2 and lon -75..-72; 24 months from 2000.
    values = np.zeros((24, 2, 4), dtype=np.float32)
    values[:, :, 0:2] = 10.0  # west half
    values[:, :, 2:4] = 30.0  # east half
    values[:, 1, 3] = np.nan  # one missing cell
    return RainGrid(
        lat=np.array([-1.0, -2.0]),
        lon=np.array([-75.0, -74.0, -73.0, -72.0]),
        first_year=2000,
        values=values,
    )


def test_district_rain_is_the_mean_of_its_cells_and_tiny_districts_use_nearest() -> None:
    grid = make_grid()
    polygons = [
        box(-75.5, -2.5, -73.5, -0.5),  # covers the 4 west cells
        box(-73.5, -2.5, -71.5, -0.5),  # covers the 4 east cells (one missing)
        box(-72.1, -1.1, -72.0, -1.0),  # too small to contain a center
        None,  # no polygon at all
    ]
    reference = [None, None, (-1.05, -72.05), (-2.0, -74.9)]

    assignment = assign_cells(grid, polygons, reference)
    rain = district_rainfall(grid, assignment, ["A", "B", "C", "D"])

    assert sorted(assignment.nearest_only) == [2, 3]
    first = rain.filter(pl.col("anio") == 2000, pl.col("mes") == 1).sort("ubigeo")
    assert first.rows() == [
        ("A", 2000, 1, 10.0),
        ("B", 2000, 1, 30.0),
        ("C", 2000, 1, 30.0),
        ("D", 2000, 1, 10.0),
    ]
    assert rain.height == 4 * 24
    assert rain.filter(pl.col("ubigeo") == "A").get_column("anio").max() == 2001


# --- transforms -------------------------------------------------------------------------


def emergencies(*rows: tuple[str, int, int, str]) -> pl.DataFrame:
    return pl.DataFrame(
        [(*r, "SIERRA") for r in rows],
        schema={
            "ubigeo": pl.Utf8,
            "anio": pl.Int32,
            "mes": pl.Int32,
            "peligro": pl.Utf8,
            "region": pl.Utf8,
        },
        orient="row",
    )


def test_target_counts_only_rain_hazards_and_history_never_sees_the_current_month() -> None:
    events = emergencies(
        ("010101", 2003, 1, "LLUVIA INTENSA"),
        ("010101", 2003, 1, "HUAYCO"),  # same month: still one positive
        ("010101", 2003, 3, "SISMO"),  # not rain
        ("010101", 2004, 1, "INUNDACION"),
    )
    frame = add_target_and_history(panel(["010101"], 2003, 2004), monthly_target(events))
    rows = {(r["anio"], r["mes"]): r for r in frame.iter_rows(named=True)}

    assert frame.height == 24
    assert rows[(2003, 1)][TARGET_COLUMN] == 1
    assert rows[(2003, 3)][TARGET_COLUMN] == 0
    assert rows[(2003, 1)]["emerg_lag1"] == 0 and rows[(2003, 2)]["emerg_lag1"] == 1
    assert rows[(2003, 1)]["emerg_hist_tasa"] == 0.0
    assert rows[(2003, 2)]["emerg_hist_tasa"] == 1.0
    assert rows[(2003, 12)]["emerg_prev_12m"] == 1
    assert rows[(2004, 1)]["emerg_prev_12m"] == 1  # Jan 2003 .. Dec 2003
    assert rows[(2004, 2)]["emerg_prev_12m"] == 1  # Feb 2003 .. Jan 2004
    assert rows[(2004, 1)]["emerg_mismo_mes_hist"] == 1  # January 2003 only
    assert rows[(2003, 1)]["emerg_mismo_mes_hist"] == 0


def test_rain_features_use_past_months_and_the_1991_2020_normal() -> None:
    rain = pl.DataFrame(
        {
            "ubigeo": ["A"] * 4,
            "anio": [1991, 2020, 2021, 2021],
            "mes": [1, 1, 1, 2],
            "lluvia_mm": [10.0, 30.0, 50.0, 5.0],
        },
        schema_overrides={"anio": pl.Int32, "mes": pl.Int32},
    )
    out = {(r["anio"], r["mes"]): r for r in rain_features(rain).iter_rows(named=True)}
    assert out[(2021, 1)]["lluvia_clim_mm"] == 20.0
    assert out[(2021, 1)]["lluvia_anom_mm"] == 30.0
    assert out[(2021, 2)]["lluvia_lag1_mm"] == 50.0
    assert out[(2021, 2)]["lluvia_3m_mm"] == 85.0


def test_enso_and_calendar_features() -> None:
    icen = pl.DataFrame(
        {"anio": [2003] * 3, "mes": [1, 2, 3], "icen": [0.1, 0.5, 0.9]},
        schema_overrides={"anio": pl.Int32, "mes": pl.Int32},
    )
    enso = enso_features(icen).row(2, named=True)
    assert enso["icen_lag1"] == 0.5 and enso["icen_lag2"] == 0.1
    assert enso["icen_3m"] == pytest.approx(0.5) and enso["nino_costero"] == 1

    cal = calendar_features(panel(["A"], 2019, 2020)).row(12, named=True)
    assert cal["periodo"] == "2020-01" and cal["split"] == "valid"
    assert cal["mes_sin"] == pytest.approx(0.0) and cal["mes_cos"] == pytest.approx(1.0)


def test_region_is_the_most_frequent_one() -> None:
    events = pl.DataFrame(
        {
            "ubigeo": ["A", "A", "A"],
            "anio": [2003] * 3,
            "mes": [1] * 3,
            "peligro": ["X"] * 3,
            "region": ["COSTA", "SIERRA", "SIERRA"],
        }
    )
    row = region_features(events).row(0, named=True)
    assert row["region_sierra"] == 1 and row["region_costa"] == 0


# --- service ----------------------------------------------------------------------------


class FakeEngine:
    def __init__(self) -> None:
        self.calls: list[tuple[RawInputs, str]] = []

    def build(self, inputs: RawInputs, output_dir: str) -> BuildReport:
        self.calls.append((inputs, output_dir))
        return BuildReport(output_dir, output_dir + "/dataset.parquet", 0, 0, "", "", 0, (), {})


def record(key: str, path: str, day: int) -> RawFileRecord:
    return RawFileRecord(
        source_key=key,
        agency="x",
        file_name="f",
        url="u",
        retrieved_at=datetime(2026, 12, day, tzinfo=UTC),
        size_bytes=1,
        sha256="0" * 64,
        license="L",
        method=AcquisitionMethod.AUTO,
        path=path,
    )


def test_service_uses_the_latest_raw_file_of_each_source(tmp_path: Path) -> None:
    manifest = CsvManifest(tmp_path)
    for key in REQUIRED_RAW_SOURCES:
        for day in (1, 3):
            path = f"x/2026-12-0{day}/{key}"
            (tmp_path / path).parent.mkdir(parents=True, exist_ok=True)
            (tmp_path / path).write_bytes(b"1")
            manifest.append(record(key, path, day))
    engine = FakeEngine()
    service = RiskDatasetService(
        manifest, engine, FixedClock(datetime(2026, 12, 4, tzinfo=UTC)), tmp_path, tmp_path / "out"
    )

    service.build()

    [(inputs, output_dir)] = engine.calls
    assert inputs["enfen_icen"] == str(tmp_path / "x/2026-12-03/enfen_icen")
    assert output_dir == str(tmp_path / "out" / "2026-12-04")


def test_service_reports_missing_raw_files(tmp_path: Path) -> None:
    service = RiskDatasetService(
        CsvManifest(tmp_path), FakeEngine(), FixedClock(), tmp_path, tmp_path / "out"
    )
    with pytest.raises(MissingRawInputError, match="enfen_icen"):
        service.build()
