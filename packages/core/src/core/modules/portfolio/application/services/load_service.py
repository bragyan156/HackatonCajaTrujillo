from core.modules.portfolio.application.ports import CarteraSinkPort, CarteraSourcePort
from core.modules.portfolio.domain.load_rules import CarteraLoadSummary


class CarteraLoadService:
    """Loads the synthetic portfolio and its forecast into the database."""

    def __init__(self, source: CarteraSourcePort, sink: CarteraSinkPort) -> None:
        self._source = source
        self._sink = sink

    async def load(self, *, commit: bool) -> CarteraLoadSummary:
        rows = self._source.read()
        written = await self._sink.write(rows, commit=commit)
        return CarteraLoadSummary(corte=rows.corte, filas=written, confirmado=commit)
