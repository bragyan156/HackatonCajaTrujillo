"""FastAPI router for CAUCE endpoints."""

from fastapi import APIRouter, Depends

from api.deps import get_cauce_service, get_principal
from api.modules.cauce import controller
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
from core.modules.auth import Principal
from core.modules.cauce import CauceService

router = APIRouter(prefix="/cauce", tags=["cauce"])


@router.get("/resumen", operation_id="getCauceResumen")
async def get_resumen(
    _principal: Principal = Depends(get_principal),
    service: CauceService = Depends(get_cauce_service),
) -> DataResponse[ResumenCarteraOut]:
    return await controller.get_resumen(service)


@router.get("/cartera", operation_id="listCauceCartera")
async def list_cartera(
    nivel_riesgo: str | None = None,
    ubigeo: str | None = None,
    asesor_id: str | None = None,
    agencia_id: str | None = None,
    search: str | None = None,
    _principal: Principal = Depends(get_principal),
    service: CauceService = Depends(get_cauce_service),
) -> DataResponse[list[ClienteCarteraOut]]:
    return await controller.list_cartera(
        service,
        nivel_riesgo=nivel_riesgo,
        ubigeo=ubigeo,
        asesor_id=asesor_id,
        agencia_id=agencia_id,
        search=search,
    )


@router.get("/cartera/{cliente_id}", operation_id="getCauceCliente")
async def get_cliente(
    cliente_id: str,
    _principal: Principal = Depends(get_principal),
    service: CauceService = Depends(get_cauce_service),
) -> DataResponse[ClienteDetalleOut]:
    return await controller.get_cliente(service, cliente_id)


@router.get("/distritos", operation_id="listCauceDistritos")
async def list_distritos(
    _principal: Principal = Depends(get_principal),
    service: CauceService = Depends(get_cauce_service),
) -> DataResponse[list[DistritoRiesgoOut]]:
    return await controller.list_distritos(service)


@router.get("/alertas", operation_id="listCauceAlertas")
async def list_alertas(
    only_unread: bool = False,
    _principal: Principal = Depends(get_principal),
    service: CauceService = Depends(get_cauce_service),
) -> DataResponse[list[AlertaOut]]:
    return await controller.list_alertas(service, only_unread=only_unread)


@router.post("/alertas/{alerta_id}/leer", operation_id="markCauceAlertaLeida")
async def mark_alerta_leida(
    alerta_id: str,
    _principal: Principal = Depends(get_principal),
    service: CauceService = Depends(get_cauce_service),
) -> DataResponse[AlertaOut]:
    return await controller.mark_alerta_leida(service, alerta_id)


@router.get("/intervenciones", operation_id="listCauceIntervenciones")
async def list_intervenciones(
    cliente_id: str | None = None,
    _principal: Principal = Depends(get_principal),
    service: CauceService = Depends(get_cauce_service),
) -> DataResponse[list[IntervencionOut]]:
    return await controller.list_intervenciones(service, cliente_id=cliente_id)


@router.post("/intervenciones", status_code=201, operation_id="createCauceIntervencion")
async def create_intervencion(
    body: IntervencionCreateIn,
    _principal: Principal = Depends(get_principal),
    service: CauceService = Depends(get_cauce_service),
) -> DataResponse[IntervencionOut]:
    return await controller.create_intervencion(service, body)


@router.patch("/intervenciones/{intervencion_id}", operation_id="updateCauceIntervencion")
async def update_intervencion(
    intervencion_id: str,
    body: IntervencionUpdateIn,
    _principal: Principal = Depends(get_principal),
    service: CauceService = Depends(get_cauce_service),
) -> DataResponse[IntervencionOut]:
    return await controller.update_intervencion(service, intervencion_id, body)


@router.get("/agencias", operation_id="listCauceAgencias")
async def list_agencias(
    _principal: Principal = Depends(get_principal),
    service: CauceService = Depends(get_cauce_service),
) -> DataResponse[list[AgenciaOut]]:
    return await controller.list_agencias(service)


@router.get("/asesores", operation_id="listCauceAsesores")
async def list_asesores(
    _principal: Principal = Depends(get_principal),
    service: CauceService = Depends(get_cauce_service),
) -> DataResponse[list[AsesorOut]]:
    return await controller.list_asesores(service)


@router.post("/escenarios/simular", operation_id="simularCauceEscenario")
async def simular_escenario(
    body: SimulacionIn,
    _principal: Principal = Depends(get_principal),
    service: CauceService = Depends(get_cauce_service),
) -> DataResponse[SimulacionOut]:
    return await controller.simular_escenario(service, body)
