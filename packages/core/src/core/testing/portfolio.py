from dataclasses import replace

from core.modules.portfolio import (
    Advisor,
    Client,
    DistrictMonth,
    DistrictOutlook,
    PortfolioConfig,
    PortfolioData,
    PortfolioDataNotFoundError,
    TrendRow,
)

SAMPLE_CONFIG = PortfolioConfig(
    zone_name="Zona Norte",
    zone_departments=("LA LIBERTAD",),
    manager_name="Lucía Vásquez",
    demo_advisor_id="AS-1301-01",
)


def sample_client(**overrides: object) -> Client:
    base = Client(
        cliente_id="CL000001",
        nombre="Rosa Quispe",
        rubro="bodega y abarrotes",
        tipo_persona="natural_con_negocio",
        tipo_local="alquilado",
        agencia_id="AG-1301",
        asesor_id="AS-1301-01",
        ubigeo="130101",
        departamento="LA LIBERTAD",
        provincia="TRUJILLO",
        distrito="TRUJILLO",
        latitud=-8.11,
        longitud=-79.02,
        creditos=1,
        tipo_credito="microempresa",
        saldo_capital=10_000.0,
        cuota_mensual=800.0,
        dias_atraso=0,
        categoria="Normal",
        categoria_esperada="Normal",
        dias_atraso_esperados=0.0,
        prob_deterioro=0.01,
        estado_climatico="alto",
        prob_clima=0.45,
        afectado=False,
        provision_constituida=100.0,
        provision_requerida_esperada=120.0,
        gasto_provisiones_esperado=20.0,
    )
    return replace(base, **overrides)  # type: ignore[arg-type]


def _outlook(
    meses: int, ubigeo: str, distrito: str, provincia: str, prob: float, estado: str
) -> DistrictOutlook:
    return DistrictOutlook(
        meses=meses,
        ubigeo=ubigeo,
        departamento="LA LIBERTAD",
        provincia=provincia,
        distrito=distrito,
        latitud=-8.0,
        longitud=-79.0,
        prob_max=prob,
        mes_pico=f"2026-{meses:02d}",
        estado=estado,
    )


def sample_portfolio_data() -> PortfolioData:
    """Two Trujillo advisors, one Virú advisor and one client outside the zone (Lima)."""
    clients = (
        sample_client(),
        sample_client(
            cliente_id="CL000002",
            nombre="Juan Pérez",
            prob_deterioro=0.8,
            dias_atraso=45,
            categoria="Deficiente",
            afectado=True,
            saldo_capital=20_000.0,
            gasto_provisiones_esperado=5_000.0,
        ),
        sample_client(
            cliente_id="CL000003",
            nombre="Ana Ruiz",
            asesor_id="AS-1301-02",
            prob_deterioro=0.3,
            saldo_capital=5_000.0,
        ),
        sample_client(
            cliente_id="CL000004",
            nombre="Luis Cotrina",
            agencia_id="AG-1312",
            asesor_id="AS-1312-01",
            ubigeo="131201",
            provincia="VIRU",
            distrito="VIRU",
            prob_deterioro=0.06,
            saldo_capital=8_000.0,
        ),
        sample_client(
            cliente_id="CL000005",
            nombre="Fuera de zona",
            agencia_id="AG-1501",
            asesor_id="AS-1501-01",
            ubigeo="150101",
            departamento="LIMA",
            provincia="LIMA",
            distrito="LIMA",
        ),
    )
    advisors = (
        Advisor("AS-1301-01", "AG-1301", "Carlos Pretell"),
        Advisor("AS-1301-02", "AG-1301", "Luz Castillo"),
        Advisor("AS-1312-01", "AG-1312", "Raúl Cotrina"),
        Advisor("AS-1501-01", "AG-1501", "Manuel Medina"),
    )
    trend = tuple(
        TrendRow(
            periodo=p,
            agencia_id=a,
            asesor_id=s,
            creditos=1,
            saldo_capital=1_000.0 * (i + 1),
            saldo_con_atraso=100.0 if p == "2025-12" else 0.0,
            provision_constituida=10.0,
        )
        for i, p in enumerate(("2025-11", "2025-12"))
        for a, s in (
            ("AG-1301", "AS-1301-01"),
            ("AG-1312", "AS-1312-01"),
            ("AG-1501", "AS-1501-01"),
        )
    )
    outlooks = tuple(
        o
        for m in (1, 2, 3)
        for o in (
            _outlook(m, "130101", "TRUJILLO", "TRUJILLO", 0.15 * m, "alto" if m >= 2 else "medio"),
            _outlook(m, "131201", "VIRU", "VIRU", 0.3 * m, "critico" if m >= 2 else "alto"),
            _outlook(m, "150101", "LIMA", "LIMA", 0.05, "bajo"),
        )
    )
    months = tuple(
        DistrictMonth(
            ubigeo=u, periodo=f"2026-{h:02d}", horizonte=h, probabilidad=p * h, estado="alto"
        )
        for h in (1, 2, 3)
        for u, p in (("130101", 0.1), ("131201", 0.25), ("150101", 0.02))
    )
    return PortfolioData(
        data_until="2025-12",
        generated_at="2026-12-04T12:00:00+00:00",
        max_months=3,
        clients=clients,
        advisors=advisors,
        trend=trend,
        outlooks=outlooks,
        months=months,
    )


class InMemoryPortfolioReader:
    def __init__(self, data: PortfolioData | None = None) -> None:
        self._data = data

    def load(self) -> PortfolioData:
        if self._data is None:
            raise PortfolioDataNotFoundError("memoria")
        return self._data
