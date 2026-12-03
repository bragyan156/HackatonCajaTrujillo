"""Business rules of the district x month risk dataset. Pure Python, no I/O."""

import unicodedata

# What the model predicts: at least one rain-driven emergency in the district that month.
# These are the hazards that rainfall and El Nino explain, and the ones CENEPRED maps
# (floods and mass movements).
RAIN_HAZARDS: frozenset[str] = frozenset(
    {
        "LLUVIA INTENSA",
        "INUNDACION",
        "HUAYCO",
        "DESLIZAMIENTO",
        "DERRUMBE DE CERRO",
        "EROSION",
    }
)

TARGET_COLUMN = "emergencia_lluvias"

# Text columns: never used as features by the trainer (it only takes numeric columns).
ID_COLUMNS: tuple[str, ...] = (
    "ubigeo",
    "departamento",
    "provincia",
    "distrito",
    "periodo",
    "split",
)

FIRST_YEAR = 2003  # INDECI starts here
CLIMATOLOGY_YEARS = (1991, 2020)  # WMO standard normal

MONTHS: dict[str, int] = {
    "ENERO": 1,
    "FEBRERO": 2,
    "MARZO": 3,
    "ABRIL": 4,
    "MAYO": 5,
    "JUNIO": 6,
    "JULIO": 7,
    "AGOSTO": 8,
    "SETIEMBRE": 9,
    "SEPTIEMBRE": 9,
    "OCTUBRE": 10,
    "NOVIEMBRE": 11,
    "DICIEMBRE": 12,
}

LEVELS: dict[str, int] = {"MUY BAJO": 1, "BAJO": 2, "MEDIO": 3, "ALTO": 4, "MUY ALTO": 5}

NINO_ICEN_THRESHOLD = 0.4  # ENFEN: warm conditions from ICEN >= 0.4


def normalize_text(value: str | None) -> str:
    """Upper case, no accents, single spaces: 'Inundación ' -> 'INUNDACION'."""
    if value is None:
        return ""
    decomposed = unicodedata.normalize("NFKD", value)
    plain = "".join(ch for ch in decomposed if not unicodedata.combining(ch))
    return " ".join(plain.upper().split())


def is_rain_hazard(peligro: str | None) -> bool:
    return normalize_text(peligro) in RAIN_HAZARDS


def parse_month(value: str | int | None) -> int | None:
    """'FEBRERO', 'Febrero', '2' or 2 -> 2. Unknown -> None."""
    if value is None:
        return None
    if isinstance(value, int):
        return value if 1 <= value <= 12 else None
    text = normalize_text(value)
    if text.isdigit():
        number = int(text)
        return number if 1 <= number <= 12 else None
    return MONTHS.get(text)


def level_to_ordinal(value: str | None) -> int | None:
    """CENEPRED levels 'Muy bajo'..'Muy alto' (also 'Alta', 'Media') -> 1..5."""
    text = normalize_text(value)
    if not text:
        return None
    text = text.replace("ALTA", "ALTO").replace("BAJA", "BAJO").replace("MEDIA", "MEDIO")
    return LEVELS.get(text)


def normalize_ubigeo(value: str | int | None) -> str | None:
    """District code as 6-digit text ('10101' -> '010101'; 'PE010101' -> '010101')."""
    if value is None:
        return None
    text = str(value).strip().upper().removeprefix("PE")
    if text.endswith(".0"):
        text = text[:-2]
    if not text.isdigit() or len(text) > 6:
        return None
    return text.zfill(6)


def split_for_year(year: int) -> str:
    """Time-based split: the model is judged on years it never saw."""
    if year <= 2019:
        return "train"
    if year <= 2022:
        return "valid"
    return "test"
