from collections.abc import Callable, Iterable, Sequence

from core.modules.raw_ingestion.application.ports import (
    RawFetcherPort,
    RawInboxPort,
    RawManifestPort,
    RawStorePort,
)
from core.modules.raw_ingestion.domain.entities import (
    AcquisitionMethod,
    FetchedFile,
    IngestionOutcome,
    OutcomeStatus,
    RawFileRecord,
    RawSourceSpec,
)
from core.modules.raw_ingestion.domain.errors import UnknownRawSourceError
from core.modules.raw_ingestion.domain.validation import validate_fetched
from core.shared.application.ports import ClockPort

OutcomeCallback = Callable[[IngestionOutcome], None]


class RawIngestionService:
    """Download every catalog source and store it unmodified, once per distinct sha256.

    One failing source never stops the others: it is reported and the run moves on.
    """

    def __init__(
        self,
        catalog: Sequence[RawSourceSpec],
        fetcher: RawFetcherPort,
        inbox: RawInboxPort,
        store: RawStorePort,
        manifest: RawManifestPort,
        clock: ClockPort,
    ) -> None:
        self._catalog = tuple(catalog)
        self._fetcher = fetcher
        self._inbox = inbox
        self._store = store
        self._manifest = manifest
        self._clock = clock

    @property
    def catalog(self) -> tuple[RawSourceSpec, ...]:
        return self._catalog

    def select(self, keys: Iterable[str] | None = None) -> list[RawSourceSpec]:
        if keys is None:
            return list(self._catalog)
        wanted = list(dict.fromkeys(keys))
        known = {spec.key: spec for spec in self._catalog}
        unknown = [key for key in wanted if key not in known]
        if unknown:
            raise UnknownRawSourceError(unknown)
        return [known[key] for key in wanted]

    async def ingest(
        self, keys: Iterable[str] | None = None, on_outcome: OutcomeCallback | None = None
    ) -> list[IngestionOutcome]:
        outcomes = []
        for spec in self.select(keys):
            outcome = await self._ingest_one(spec)
            outcomes.append(outcome)
            if on_outcome is not None:
                on_outcome(outcome)
        return outcomes

    async def _ingest_one(self, spec: RawSourceSpec) -> IngestionOutcome:
        previous = [r for r in self._manifest.list() if r.source_key == spec.key]
        fetched: FetchedFile | None = None
        try:
            if spec.method is AcquisitionMethod.MANUAL:
                fetched = self._inbox.find(spec)
                if fetched is None:
                    return self._manual_missing(spec, previous)
            else:
                fetched = await self._fetcher.fetch(spec)

            validate_fetched(spec, fetched)

            same = next((r for r in previous if r.sha256 == fetched.sha256), None)
            if same is not None:
                self._discard(spec, fetched)
                return IngestionOutcome(
                    spec.key, OutcomeStatus.UNCHANGED, f"sha256 sin cambios: {same.path}", same
                )

            now = self._clock.now()
            path = self._store.save(fetched, spec, now.date(), move=True)
            record = RawFileRecord(
                source_key=spec.key,
                agency=spec.agency,
                file_name=spec.file_name,
                url=fetched.url,
                retrieved_at=now,
                size_bytes=fetched.size_bytes,
                sha256=fetched.sha256,
                license=spec.license,
                method=spec.method,
                path=path,
            )
            self._manifest.append(record)
            label = "nueva version" if previous else "nuevo"
            return IngestionOutcome(spec.key, OutcomeStatus.STORED, f"{label}: {path}", record)
        except Exception as exc:
            if fetched is not None:
                self._discard(spec, fetched)
            return IngestionOutcome(spec.key, OutcomeStatus.FAILED, f"{type(exc).__name__}: {exc}")

    def _discard(self, spec: RawSourceSpec, fetched: FetchedFile) -> None:
        # Manual files belong to the person who downloaded them: never deleted here.
        if spec.method is AcquisitionMethod.AUTO:
            self._store.discard(fetched)

    @staticmethod
    def _manual_missing(spec: RawSourceSpec, previous: list[RawFileRecord]) -> IngestionOutcome:
        if previous:
            latest = previous[-1]
            return IngestionOutcome(
                spec.key,
                OutcomeStatus.UNCHANGED,
                f"sin archivo nuevo en el inbox; se mantiene {latest.path}",
                latest,
            )
        return IngestionOutcome(
            spec.key,
            OutcomeStatus.MISSING,
            f"descarga manual pendiente: baja {spec.url} en el navegador y copialo "
            f"a _inbox/{spec.agency}/{spec.file_name}",
        )
