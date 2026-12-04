from typing import Protocol

from core.modules.portfolio.domain.entities import PortfolioData


class PortfolioReaderPort(Protocol):
    """The latest synthetic portfolio joined with the latest stored forecast."""

    def load(self) -> PortfolioData: ...
