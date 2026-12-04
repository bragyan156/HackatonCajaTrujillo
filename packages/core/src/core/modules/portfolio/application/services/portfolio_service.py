from dataclasses import replace

from core.modules.portfolio.application.ports import PortfolioReaderPort
from core.modules.portfolio.domain import views
from core.modules.portfolio.domain.entities import (
    Client,
    Monitor,
    PortfolioConfig,
    PortfolioData,
    TrendPoint,
    Viewer,
    Workspace,
)


class PortfolioQueryService:
    """Read-only views of the synthetic portfolio and the model's forecast for one viewer.

    Managers (role ``admin``) see the configured zone. Everyone else sees the advisor linked
    to their login (``Advisor.user_id``), or the demo advisor when they have none."""

    def __init__(self, reader: PortfolioReaderPort, config: PortfolioConfig) -> None:
        self._reader = reader
        self._config = config

    @staticmethod
    def viewer_for(role: str) -> Viewer:
        return Viewer.MANAGER if role == "admin" else Viewer.ADVISOR

    def _scope(self, data: PortfolioData, role: str, user_id: str | None) -> PortfolioConfig:
        """The config whose advisor is the caller's own one, when they are a linked advisor."""
        if role == "admin" or user_id is None:
            return self._config
        for advisor in data.advisors:
            if advisor.user_id == user_id:
                return replace(self._config, demo_advisor_id=advisor.asesor_id)
        return self._config

    def workspace(self, role: str, user_id: str | None = None) -> Workspace:
        data = self._reader.load()
        return views.workspace(data, self._scope(data, role, user_id), self.viewer_for(role))

    def clients(self, role: str, user_id: str | None = None) -> list[Client]:
        data = self._reader.load()
        config = self._scope(data, role, user_id)
        clients = views.scoped_clients(data, config, self.viewer_for(role))
        return sorted(clients, key=lambda c: (-c.prob_deterioro, -c.saldo_capital))

    def trend(
        self, role: str, agencia_id: str | None = None, user_id: str | None = None
    ) -> tuple[TrendPoint, ...]:
        data = self._reader.load()
        config = self._scope(data, role, user_id)
        return views.trend(data, config, self.viewer_for(role), agencia_id)

    def monitor(self, role: str, meses: int, user_id: str | None = None) -> Monitor:
        data = self._reader.load()
        return views.monitor(data, self._scope(data, role, user_id), self.viewer_for(role), meses)
