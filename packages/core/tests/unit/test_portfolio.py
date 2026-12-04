from dataclasses import replace

import pytest

from core.modules.portfolio import (
    AdvisorNotFoundError,
    InvalidMonitorWindowError,
    PortfolioDataNotFoundError,
    PortfolioQueryService,
    RiskLevel,
    Viewer,
    risk_level,
)
from core.testing import SAMPLE_CONFIG, InMemoryPortfolioReader, sample_portfolio_data


@pytest.fixture
def service() -> PortfolioQueryService:
    return PortfolioQueryService(InMemoryPortfolioReader(sample_portfolio_data()), SAMPLE_CONFIG)


@pytest.mark.parametrize(
    ("prob", "level"),
    [
        (0.8, RiskLevel.CRITICO),
        (0.5, RiskLevel.CRITICO),
        (0.3, RiskLevel.VULNERABLE),
        (0.06, RiskLevel.EXPUESTO),
        (0.01, RiskLevel.BAJO),
    ],
)
def test_risk_level_comes_from_the_probability_of_deterioration(
    prob: float, level: RiskLevel
) -> None:
    assert risk_level(prob) is level


def test_admin_is_the_zone_manager_and_everyone_else_the_demo_advisor() -> None:
    assert PortfolioQueryService.viewer_for("admin") is Viewer.MANAGER
    assert PortfolioQueryService.viewer_for("analyst") is Viewer.ADVISOR
    assert PortfolioQueryService.viewer_for("viewer") is Viewer.ADVISOR


LUZ_USER = "00000000-0000-0000-0000-0000000000aa"


def _linked_service() -> PortfolioQueryService:
    """Luz Castillo (AS-1301-02) has a login; the other advisors do not."""
    data = sample_portfolio_data()
    advisors = tuple(
        replace(a, user_id=LUZ_USER) if a.asesor_id == "AS-1301-02" else a for a in data.advisors
    )
    return PortfolioQueryService(
        InMemoryPortfolioReader(replace(data, advisors=advisors)), SAMPLE_CONFIG
    )


def test_a_linked_advisor_sees_their_own_portfolio() -> None:
    service = _linked_service()
    ws = service.workspace("analyst", LUZ_USER)
    assert (ws.profile.nombre, ws.profile.asesor_id) == ("Luz Castillo", "AS-1301-02")
    assert {c.asesor_id for c in service.clients("analyst", LUZ_USER)} == {"AS-1301-02"}
    monitor = service.monitor("analyst", 3, LUZ_USER)
    assert sum(a.clientes for a in monitor.agencies) == len(service.clients("analyst", LUZ_USER))
    assert service.trend("analyst", user_id=LUZ_USER) != service.trend("analyst")


def test_a_user_without_an_advisor_sees_the_demo_advisor_and_admin_the_zone() -> None:
    service = _linked_service()
    other = "00000000-0000-0000-0000-0000000000bb"
    assert service.workspace("analyst", other).profile.asesor_id == "AS-1301-01"
    assert service.workspace("viewer").profile.asesor_id == "AS-1301-01"
    # A manager who is also linked to an advisor still sees the zone.
    assert service.workspace("admin", LUZ_USER).profile.perfil is Viewer.MANAGER


def test_the_manager_sees_the_zone_only(service: PortfolioQueryService) -> None:
    ws = service.workspace("admin")
    assert ws.profile.nombre == "Lucía Vásquez"
    assert ws.profile.ambito == "Zona Norte · 2 agencias"
    assert [a.agencia_id for a in ws.agencies] == ["AG-1301", "AG-1312"]
    trujillo = ws.agencies[0]
    assert trujillo.nombre == "Trujillo"
    assert (trujillo.clientes, trujillo.asesores) == (3, 2)
    assert trujillo.saldo_capital == 35_000.0
    assert trujillo.saldo_con_atraso == 100.0
    assert trujillo.clientes_por_nivel == {"critico": 1, "vulnerable": 1, "expuesto": 0, "bajo": 1}
    assert trujillo.clientes_afectados == 1
    assert [a.nombre for a in ws.advisors] == ["Carlos Pretell", "Luz Castillo", "Raúl Cotrina"]
    assert {c.cliente_id for c in service.clients("admin")} == {
        "CL000001",
        "CL000002",
        "CL000003",
        "CL000004",
    }


def test_the_advisor_sees_only_their_clients_riskiest_first(service: PortfolioQueryService) -> None:
    ws = service.workspace("analyst")
    assert (ws.profile.perfil, ws.profile.nombre, ws.profile.agencia_id) == (
        Viewer.ADVISOR,
        "Carlos Pretell",
        "AG-1301",
    )
    assert ws.profile.ambito == "Trujillo · 2 clientes"
    assert [c.cliente_id for c in service.clients("viewer")] == ["CL000002", "CL000001"]


def test_trend_sums_the_visible_portfolio_by_month(service: PortfolioQueryService) -> None:
    zone = service.trend("admin")
    assert [(p.periodo, p.creditos, p.saldo_capital) for p in zone] == [
        ("2025-11", 2, 2_000.0),
        ("2025-12", 2, 4_000.0),
    ]
    assert [p.saldo_capital for p in service.trend("admin", "AG-1312")] == [1_000.0, 2_000.0]


def test_monitor_reports_each_agency_from_the_model(service: PortfolioQueryService) -> None:
    m = service.monitor("admin", 2)
    assert (m.periodo_desde, m.periodo_hasta) == ("2026-01", "2026-02")
    viru = next(a for a in m.agencies if a.agencia_id == "AG-1312")
    assert (viru.prob_max, viru.estado, viru.distrito_pico, viru.mes_pico) == (
        0.6,
        "critico",
        "Viru",
        "2026-02",
    )
    assert (viru.clientes_expuestos, viru.saldo_expuesto) == (1, 8_000.0)
    assert [(p.periodo, p.probabilidad) for p in viru.serie] == [
        ("2026-01", 0.25),
        ("2026-02", 0.5),
    ]
    assert viru.confianza == "media"
    # Critical districts first, then by probability; districts outside the zone never alert.
    assert [(a.distrito, a.estado, a.clientes) for a in m.alerts] == [
        ("Viru", "critico", 1),
        ("Trujillo", "alto", 3),
    ]


def test_monitor_with_one_month_has_high_confidence_and_fewer_alerts(
    service: PortfolioQueryService,
) -> None:
    m = service.monitor("analyst", 1)
    assert [a.confianza for a in m.agencies] == ["alta"]
    assert m.alerts == ()  # Trujillo is only "medio" next month


def test_errors(service: PortfolioQueryService) -> None:
    with pytest.raises(InvalidMonitorWindowError):
        service.monitor("admin", 4)
    with pytest.raises(PortfolioDataNotFoundError):
        PortfolioQueryService(InMemoryPortfolioReader(), SAMPLE_CONFIG).workspace("admin")
    missing = SAMPLE_CONFIG.__class__(
        zone_name="Z", zone_departments=(), manager_name="M", demo_advisor_id="AS-9999-01"
    )
    with pytest.raises(AdvisorNotFoundError):
        PortfolioQueryService(InMemoryPortfolioReader(sample_portfolio_data()), missing).clients(
            "analyst"
        )
