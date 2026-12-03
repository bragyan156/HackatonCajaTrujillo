from typing import Protocol

from core.modules.risk_dataset.domain.entities import BuildReport, RawInputs


class RiskDatasetEnginePort(Protocol):
    """Reads the raw files, cleans them and writes the training table to ``output_dir``."""

    def build(self, inputs: RawInputs, output_dir: str) -> BuildReport: ...
