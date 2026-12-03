from dataclasses import dataclass, field

# Raw-ingestion catalog keys this dataset is built from.
REQUIRED_RAW_SOURCES: tuple[str, ...] = (
    "indeci_emergencias_2003_2025",
    "enfen_icen",
    "senamhi_piscop_mensual",
    "cenepred_escenario_nino_lluvias",
    "cenepred_escenario_deficit_hidrico",
    "hdx_limites_administrativos_shp",
)


@dataclass(frozen=True, slots=True)
class RawInputs:
    """Absolute paths of the raw files used, by catalog key."""

    paths: dict[str, str]

    def __getitem__(self, key: str) -> str:
        return self.paths[key]


@dataclass(frozen=True, slots=True)
class BuildReport:
    output_dir: str
    dataset_path: str
    rows: int
    districts: int
    first_period: str
    last_period: str
    positives: int
    features: tuple[str, ...]
    rows_by_split: dict[str, int]
    notes: tuple[str, ...] = field(default=())

    @property
    def positive_rate(self) -> float:
        return self.positives / self.rows if self.rows else 0.0
