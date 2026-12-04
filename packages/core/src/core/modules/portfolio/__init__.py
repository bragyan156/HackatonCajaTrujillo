"""Synthetic portfolio + model forecast, scoped to the viewer (manager or advisor)."""

from core.modules.portfolio.application.ports import (
    CarteraSinkPort,
    CarteraSourcePort,
    PortfolioReaderPort,
)
from core.modules.portfolio.application.services import CarteraLoadService, PortfolioQueryService
from core.modules.portfolio.domain import load_rules
from core.modules.portfolio.domain.entities import (
    CLIENT_WINDOW,
    RISK_ORDER,
    Advisor,
    AdvisorSummary,
    AgencyOutlook,
    AgencySummary,
    Client,
    ClimateAlert,
    DistrictMonth,
    DistrictOutlook,
    Monitor,
    MonthPoint,
    PortfolioConfig,
    PortfolioData,
    Profile,
    RiskLevel,
    TrendPoint,
    TrendRow,
    Viewer,
    Workspace,
    risk_level,
)
from core.modules.portfolio.domain.errors import (
    AdvisorNotFoundError,
    InvalidMonitorWindowError,
    PortfolioDataNotFoundError,
)
from core.modules.portfolio.domain.load_rules import CarteraLoadSummary, CarteraRows
from core.modules.portfolio.infrastructure.adapters import (
    ParquetCarteraSource,
    ParquetPortfolioReader,
)
from core.modules.portfolio.infrastructure.persistence.sqlalchemy import (
    SqlCarteraSink,
    SqlPortfolioReader,
)

__all__ = [
    "CLIENT_WINDOW",
    "RISK_ORDER",
    "Advisor",
    "AdvisorNotFoundError",
    "AdvisorSummary",
    "AgencyOutlook",
    "AgencySummary",
    "CarteraLoadService",
    "CarteraLoadSummary",
    "CarteraRows",
    "CarteraSinkPort",
    "CarteraSourcePort",
    "Client",
    "ClimateAlert",
    "DistrictMonth",
    "DistrictOutlook",
    "InvalidMonitorWindowError",
    "Monitor",
    "MonthPoint",
    "ParquetCarteraSource",
    "ParquetPortfolioReader",
    "PortfolioConfig",
    "PortfolioData",
    "PortfolioDataNotFoundError",
    "PortfolioQueryService",
    "PortfolioReaderPort",
    "Profile",
    "RiskLevel",
    "SqlCarteraSink",
    "SqlPortfolioReader",
    "TrendPoint",
    "TrendRow",
    "Viewer",
    "Workspace",
    "load_rules",
    "risk_level",
]
