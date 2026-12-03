"""District-month rainfall from the PISCOp grid (NetCDF4/HDF5, 0.1 degree cells)."""

from collections.abc import Sequence
from dataclasses import dataclass

import h5py
import numpy as np
import numpy.typing as npt
import polars as pl
import shapely
from shapely.geometry.base import BaseGeometry

from core.modules.risk_dataset.domain.errors import UnexpectedRawLayoutError
from core.modules.risk_dataset.infrastructure.adapters.readers import pisco_years

_FILL_BELOW = -1e30  # PISCOp marks missing cells with -1.175e38


@dataclass(frozen=True, slots=True)
class RainGrid:
    lat: npt.NDArray[np.float64]  # (n_lat,)
    lon: npt.NDArray[np.float64]  # (n_lon,)
    first_year: int
    values: npt.NDArray[np.float32]  # (months, n_lat, n_lon), NaN where missing

    @property
    def months(self) -> int:
        return int(self.values.shape[0])


def read_pisco(path: str) -> RainGrid:
    with h5py.File(path, "r") as nc:
        if "precipitation" not in nc:
            raise UnexpectedRawLayoutError(f"PISCOp: no hay variable 'precipitation' en {path}")
        var = nc["precipitation"]
        long_name = var.attrs.get("long_name", b"")
        long_name = long_name.decode() if isinstance(long_name, bytes) else str(long_name)
        values = np.asarray(var[...], dtype=np.float32)
        lat = np.asarray(nc["latitude"][...], dtype=np.float64)
        lon = np.asarray(nc["longitude"][...], dtype=np.float64)
    if values.shape[1:] != (lat.size, lon.size):
        raise UnexpectedRawLayoutError(f"PISCOp: forma inesperada {values.shape}")
    values[values < _FILL_BELOW] = np.nan
    first_year, _ = pisco_years(long_name, values.shape[0])
    return RainGrid(lat=lat, lon=lon, first_year=first_year, values=values)


@dataclass(frozen=True, slots=True)
class CellAssignment:
    """Pairs (flat grid cell, district index); a district may own many cells."""

    cells: npt.NDArray[np.int64]
    districts: npt.NDArray[np.int64]
    nearest_only: tuple[int, ...]  # districts whose rain comes from the nearest cell


def assign_cells(
    grid: RainGrid,
    polygons: Sequence[BaseGeometry | None],
    reference_points: Sequence[tuple[float, float] | None],
) -> CellAssignment:
    """Cell centers inside each polygon. Districts with no cell inside (small, or without a
    polygon) take the nearest valid cell to their reference point (lat, lon)."""
    lon2d, lat2d = np.meshgrid(grid.lon, grid.lat)
    valid = ~np.all(np.isnan(grid.values), axis=0).ravel()
    flat_lat, flat_lon = lat2d.ravel(), lon2d.ravel()

    indexed = [(i, g) for i, g in enumerate(polygons) if g is not None and not g.is_empty]
    pairs_cell: list[npt.NDArray[np.int64]] = []
    pairs_district: list[npt.NDArray[np.int64]] = []
    if indexed:
        tree = shapely.STRtree([g for _, g in indexed])
        candidates = np.flatnonzero(valid)
        points = shapely.points(flat_lon[candidates], flat_lat[candidates])
        point_idx, geom_idx = tree.query(points, predicate="within")
        # a point on a shared border may match two polygons: keep the first
        _, first = np.unique(point_idx, return_index=True)
        point_idx, geom_idx = point_idx[first], geom_idx[first]
        owner = np.array([i for i, _ in indexed], dtype=np.int64)
        pairs_cell.append(candidates[point_idx].astype(np.int64))
        pairs_district.append(owner[geom_idx])

    covered = set(np.concatenate(pairs_district).tolist()) if pairs_district else set()
    valid_idx = np.flatnonzero(valid)
    nearest_only = []
    for district, point in enumerate(reference_points):
        if district in covered or point is None:
            continue
        lat, lon = point
        dist = (flat_lat[valid_idx] - lat) ** 2 + (flat_lon[valid_idx] - lon) ** 2
        pairs_cell.append(np.array([valid_idx[int(np.argmin(dist))]], dtype=np.int64))
        pairs_district.append(np.array([district], dtype=np.int64))
        nearest_only.append(district)

    if not pairs_cell:
        return CellAssignment(np.empty(0, np.int64), np.empty(0, np.int64), ())
    return CellAssignment(
        cells=np.concatenate(pairs_cell),
        districts=np.concatenate(pairs_district),
        nearest_only=tuple(nearest_only),
    )


def district_rainfall(
    grid: RainGrid, assignment: CellAssignment, ubigeos: Sequence[str]
) -> pl.DataFrame:
    """Long table ubigeo, anio, mes, lluvia_mm: mean of the district's cells each month.
    Districts with no cell at all are left out."""
    n_districts = len(ubigeos)
    flat = grid.values.reshape(grid.months, -1)[:, assignment.cells]  # (months, pairs)
    present = ~np.isnan(flat)
    sums = np.zeros((grid.months, n_districts))
    counts = np.zeros((grid.months, n_districts))
    for month in range(grid.months):
        sums[month] = np.bincount(
            assignment.districts,
            weights=np.where(present[month], flat[month], 0.0),
            minlength=n_districts,
        )
        counts[month] = np.bincount(
            assignment.districts, weights=present[month], minlength=n_districts
        )
    with np.errstate(invalid="ignore", divide="ignore"):
        mean = sums / counts  # NaN where the district has no data
    month_index = np.arange(grid.months)
    years = grid.first_year + month_index // 12
    months = month_index % 12 + 1
    frame = pl.DataFrame(
        {
            "ubigeo": np.repeat(np.asarray(ubigeos, dtype=object), grid.months),
            "anio": np.tile(years, n_districts).astype(np.int32),
            "mes": np.tile(months, n_districts).astype(np.int32),
            "lluvia_mm": mean.T.ravel(),
        },
        schema_overrides={"ubigeo": pl.Utf8},
    )
    return frame.with_columns(pl.col("lluvia_mm").fill_nan(None)).drop_nulls("lluvia_mm")
