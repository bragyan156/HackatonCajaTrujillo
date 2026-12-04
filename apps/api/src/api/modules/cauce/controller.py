"""Thin HTTP controller for CAUCE endpoints."""

from api.modules.cauce.schemas import (
    AgenciaOut,
    AlertaOut,
    AsesorOut,
    ClienteCarteraOut,
    ClienteDetalleOut,
    DistritoRiesgoOut,
    IntervencionCreateIn,
    IntervencionOut,
    IntervencionUpdateIn,
    ResumenCarteraOut,
    SimulacionIn,
    SimulacionOut,
)
from api.schemas import DataResponse
from core.modules.cauce import CauceService, CreateIntervencionInput, UpdateIntervencionInput


async def get_resumen(service: CauceService) -> DataResponse[ResumenCarteraOut]:
    return DataResponse(data=ResumenCarteraOut.from_domain(await service.get_resumen()))


async def list_cartera(
    service: CauceService,
    *,
    nivel_riesgo: str | None = None,
    ubigeo: str | None = None,
    asesor_id: str | None = None,
    agencia_id: str | None = None,
    search: str | None = None,
) -> DataResponse[list[ClienteCarteraOut]]:
    items = await service.list_cartera(
        nivel_riesgo=nivel_riesgo,
        ubigeo=ubigeo,
        asesor_id=asesor_id,
        agencia_id=agencia_id,
        search=search,
    )
    return DataResponse(data=[ClienteCarteraOut.from_domain(i) for i in items])


async def get_cliente(service: CauceService, cliente_id: str) -> DataResponse[ClienteDetalleOut]:
    return DataResponse(data=ClienteDetalleOut.from_domain(await service.get_cliente(cliente_id)))


async def list_distritos(service: CauceService) -> DataResponse[list[DistritoRiesgoOut]]:
    items = await service.list_distritos()
    return DataResponse(data=[DistritoRiesgoOut.from_domain(i) for i in items])


async def list_alertas(
    service: CauceService, *, only_unread: bool = False
) -> DataResponse[list[AlertaOut]]:
    items = await service.list_alertas(only_unread=only_unread)
    return DataResponse(data=[AlertaOut.from_domain(i) for i in items])


async def mark_alerta_leida(service: CauceService, alerta_id: str) -> DataResponse[AlertaOut]:
    return DataResponse(data=AlertaOut.from_domain(await service.mark_alerta_leida(alerta_id)))


async def list_intervenciones(
    service: CauceService, *, cliente_id: str | None = None
) -> DataResponse[list[IntervencionOut]]:
    items = await service.list_intervenciones(cliente_id=cliente_id)
    return DataResponse(data=[IntervencionOut.from_domain(i) for i in items])


async def create_intervencion(
    service: CauceService, body: IntervencionCreateIn
) -> DataResponse[IntervencionOut]:
    created = await service.create_intervencion(
        CreateIntervencionInput(
            cliente_id=body.cliente_id,
            credito_id=body.credito_id,
            asesor_id=body.asesor_id,
            nivel_riesgo_asignado=body.nivel_riesgo_asignado,
            nivel_verificacion=body.nivel_verificacion,
            tipo_accion=body.tipo_accion,
            estado_negocio=body.estado_negocio,
            compromiso_pago_fecha=body.compromiso_pago_fecha,
            observaciones=body.observaciones,
        )
    )
    return DataResponse(data=IntervencionOut.from_domain(created))


async def update_intervencion(
    service: CauceService, intervencion_id: str, body: IntervencionUpdateIn
) -> DataResponse[IntervencionOut]:
    updated = await service.update_intervencion(
        intervencion_id,
        UpdateIntervencionInput(
            resultado=body.resultado,
            estado_negocio=body.estado_negocio,
            observaciones=body.observaciones,
            compromiso_pago_fecha=body.compromiso_pago_fecha,
        ),
    )
    return DataResponse(data=IntervencionOut.from_domain(updated))


async def list_agencias(service: CauceService) -> DataResponse[list[AgenciaOut]]:
    return DataResponse(data=[AgenciaOut.from_domain(i) for i in await service.list_agencias()])


async def list_asesores(service: CauceService) -> DataResponse[list[AsesorOut]]:
    return DataResponse(data=[AsesorOut.from_domain(i) for i in await service.list_asesores()])


async def simular_escenario(
    service: CauceService, body: SimulacionIn
) -> DataResponse[SimulacionOut]:
    res = await service.simular_escenario(
        horizonte_meses=body.horizonte_meses,
        severidad=body.severidad,
    )
    return DataResponse(data=SimulacionOut.from_domain(res))
