from pathlib import Path

from core.modules.raw_ingestion.application.ports import RawManifestPort
from core.modules.raw_ingestion.domain.entities import RawFileRecord
from core.modules.risk_dataset.application.ports import RiskDatasetEnginePort
from core.modules.risk_dataset.domain.entities import REQUIRED_RAW_SOURCES, BuildReport, RawInputs
from core.modules.risk_dataset.domain.errors import MissingRawInputError
from core.shared.application.ports import ClockPort


class RiskDatasetService:
    """Build the district x month training table from the latest raw file of each source.

    Raw files are only read, never changed. Each build goes to ``<output_root>/<YYYY-MM-DD>/``.
    """

    def __init__(
        self,
        manifest: RawManifestPort,
        engine: RiskDatasetEnginePort,
        clock: ClockPort,
        raw_root: Path,
        output_root: Path,
    ) -> None:
        self._manifest = manifest
        self._engine = engine
        self._clock = clock
        self._raw_root = raw_root
        self._output_root = output_root

    def resolve_inputs(self) -> RawInputs:
        latest: dict[str, RawFileRecord] = {}
        for record in self._manifest.list():
            current = latest.get(record.source_key)
            if current is None or record.retrieved_at >= current.retrieved_at:
                latest[record.source_key] = record
        missing = [key for key in REQUIRED_RAW_SOURCES if key not in latest]
        paths = {
            key: self._raw_root / latest[key].path for key in REQUIRED_RAW_SOURCES if key in latest
        }
        missing += [key for key, path in paths.items() if not path.is_file()]
        if missing:
            raise MissingRawInputError(missing)
        return RawInputs({key: str(path) for key, path in paths.items()})

    def build(self) -> BuildReport:
        inputs = self.resolve_inputs()
        output_dir = self._output_root / self._clock.now().date().isoformat()
        return self._engine.build(inputs, str(output_dir))
