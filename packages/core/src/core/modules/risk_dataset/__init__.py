"""Risk dataset module: clean the raw public files into a district x month training table.

Reads ``data/raw`` (see raw_ingestion) and writes ``<output_root>/<YYYY-MM-DD>/dataset.parquet``.
Public API only.
"""

from core.modules.risk_dataset.application.ports import RiskDatasetEnginePort
from core.modules.risk_dataset.application.services import RiskDatasetService
from core.modules.risk_dataset.domain.entities import REQUIRED_RAW_SOURCES, BuildReport, RawInputs
from core.modules.risk_dataset.domain.errors import MissingRawInputError, UnexpectedRawLayoutError
from core.modules.risk_dataset.domain.features import FEATURE_COLUMNS, FEATURE_DESCRIPTIONS
from core.modules.risk_dataset.domain.rules import TARGET_COLUMN
from core.modules.risk_dataset.infrastructure.adapters import PolarsRiskDatasetEngine

__all__ = [
    "FEATURE_COLUMNS",
    "FEATURE_DESCRIPTIONS",
    "REQUIRED_RAW_SOURCES",
    "TARGET_COLUMN",
    "BuildReport",
    "MissingRawInputError",
    "PolarsRiskDatasetEngine",
    "RawInputs",
    "RiskDatasetEnginePort",
    "RiskDatasetService",
    "UnexpectedRawLayoutError",
]
