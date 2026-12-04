"""Router tests for the CAUCE endpoints using in-memory fakes."""

import pytest
from httpx import ASGITransport, AsyncClient

from api.main import create_app
from core.modules.auth import TokenClaims
from core.modules.cauce import ClienteCarteraItem, FactorRiesgo
from core.testing import build_test_container


def _sample_item() -> ClienteCarteraItem:
    return ClienteCarteraItem(
        credito_id="44444444-4444-4444-8444-444444444401",
        cliente_id="33333333-3333-4333-8333-333333333301",
        codigo_cliente="CLI-1001",
        nombre="Bodega Santa Rosa EIRL",
        tipo_credito_sbs="microempresa",
        producto="capital_trabajo",
        sector_economico="comercio",
        rubro_actividad="bodega_abarrotes",
        dependencia_climatica_max=4,
        ubigeo="130102",
        distrito="El Porvenir",
        provincia="Trujillo",
        latitud=-8.081,
        longitud=-79.001,
        agencia_id="11111111-1111-4111-8111-111111111102",
        agencia_nombre="Agencia El Porvenir",
        asesor_id="22222222-2222-4222-8222-222222222202",
        asesor_nombre="Carlos Paredes Vega",
        saldo_capital=18500.0,
        cuota_mensual=1350.0,
        dias_atraso=4,
        calificacion_sbs="normal",
        provision_actual=185.0,
        tipo_garantia_sbs="sin_garantia",
        valor_garantia=0.0,
        es_reprogramado=False,
        es_refinanciado=False,
        prob_deterioro_60d=0.78,
        prob_deterioro_30d=0.55,
        nivel_riesgo="rojo",
        perdida_esperada=14430.0,
        prob_emergencia_climatica=0.86,
        factores=[FactorRiesgo(factor="Lluvia anómala", peso=0.45, valor=94.0)],
    )


@pytest.mark.asyncio
async def test_cauce_endpoints_and_sbs_simulation() -> None:
    container = build_test_container(
        tokens={"tok": TokenClaims(user_id="user-1", email="asesor@cajatrujillo.pe")}
    )
    container.cauce_repository.cartera.append(_sample_item())  # type: ignore[attr-defined]
    app = create_app(container)

    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        headers = {"Authorization": "Bearer tok"}
        res = await client.get("/api/v1/cauce/resumen", headers=headers)
        assert res.status_code == 200
        assert res.json()["data"]["total_clientes"] == 1

        cartera = await client.get("/api/v1/cauce/cartera", headers=headers)
        assert cartera.status_code == 200
        assert len(cartera.json()["data"]) == 1

        sim = await client.post(
            "/api/v1/cauce/escenarios/simular",
            headers=headers,
            json={"horizonte_meses": 6, "severidad": "fuerte"},
        )
        assert sim.status_code == 200
        sim_data = sim.json()["data"]
        assert sim_data["total_clientes_evaluados"] == 1
        assert sim_data["gasto_provisiones_total"] > 0

        created = await client.post(
            "/api/v1/cauce/intervenciones",
            headers=headers,
            json={
                "cliente_id": "33333333-3333-4333-8333-333333333301",
                "credito_id": "44444444-4444-4444-8444-444444444401",
                "nivel_riesgo_asignado": "rojo",
                "nivel_verificacion": 2,
                "tipo_accion": "visita",
                "observaciones": "Visita programada",
            },
        )
        assert created.status_code == 201
        assert created.json()["data"]["tipo_accion"] == "visita"
