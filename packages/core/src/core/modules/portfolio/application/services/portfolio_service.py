from core.modules.portfolio.application.ports import PortfolioReaderPort
from core.modules.portfolio.domain import views
from core.modules.portfolio.domain.entities import (
    Client,
    Monitor,
    PortfolioConfig,
    TrendPoint,
    Viewer,
    Workspace,
)


class PortfolioQueryService:
    """Read-only views of the synthetic portfolio and the model's forecast for one viewer.

    Managers (role ``admin``) see the configured zone; everyone else sees the demo advisor."""

    def __init__(self, reader: PortfolioReaderPort, config: PortfolioConfig) -> None:
        self._reader = reader
        self._config = config

    @staticmethod
    def viewer_for(role: str) -> Viewer:
        return Viewer.MANAGER if role == "admin" else Viewer.ADVISOR

    def workspace(self, role: str) -> Workspace:
        return views.workspace(self._reader.load(), self._config, self.viewer_for(role))

    def clients(self, role: str) -> list[Client]:
        data = self._reader.load()
        clients = views.scoped_clients(data, self._config, self.viewer_for(role))
        return sorted(clients, key=lambda c: (-c.prob_deterioro, -c.saldo_capital))

    def trend(self, role: str, agencia_id: str | None = None) -> tuple[TrendPoint, ...]:
        return views.trend(self._reader.load(), self._config, self.viewer_for(role), agencia_id)

    def monitor(self, role: str, meses: int) -> Monitor:
        return views.monitor(self._reader.load(), self._config, self.viewer_for(role), meses)
