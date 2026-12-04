from typing import Protocol

from core.modules.portfolio.domain.entities import PortfolioData
from core.modules.portfolio.domain.load_rules import CarteraRows


class PortfolioReaderPort(Protocol):
    """The latest synthetic portfolio joined with the latest stored forecast."""

    def load(self) -> PortfolioData: ...


class CarteraSourcePort(Protocol):
    """The portfolio and its model forecast, already shaped as rows of the CAUCE schema."""

    def read(self) -> CarteraRows: ...


class CarteraSinkPort(Protocol):
    """Upserts every table in one transaction; rolls it back unless ``commit``.

    Returns the rows written per table.
    """

    async def write(self, rows: CarteraRows, *, commit: bool) -> dict[str, int]: ...
