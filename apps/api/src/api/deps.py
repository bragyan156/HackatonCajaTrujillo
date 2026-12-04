"""FastAPI dependencies. Everything is read from ``request.app.state.container``."""

from fastapi import Depends, Request

from core.container import Container
from core.modules.auth import Principal
from core.modules.credit_risk import ProvisionForecastQueryService
from core.modules.evidence import EvidenceService
from core.modules.portfolio import PortfolioQueryService
from core.modules.risk import RiskService
from core.shared.domain.errors import UnauthorizedError


def get_container(request: Request) -> Container:
    container: Container = request.app.state.container
    return container


def get_principal(request: Request) -> Principal:
    principal: Principal | None = getattr(request.state, "principal", None)
    if principal is None:
        raise UnauthorizedError("Authentication required")
    return principal


def get_evidence_service(container: Container = Depends(get_container)) -> EvidenceService:
    return container.evidence_service


def get_risk_service(container: Container = Depends(get_container)) -> RiskService:
    return container.risk_service


def get_credit_risk_service(
    container: Container = Depends(get_container),
) -> ProvisionForecastQueryService:
    return container.credit_risk_service


def get_portfolio_service(container: Container = Depends(get_container)) -> PortfolioQueryService:
    return container.portfolio_query_service
