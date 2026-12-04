"""In-memory fake repository for CAUCE unit and router tests."""

from datetime import UTC, datetime
from uuid import uuid4

from core.modules.cauce.domain.entities import (
    AgenciaItem,
    AlertaItem,
    AsesorItem,
    ClienteCarteraItem,
    ClienteDetalle,
    CreateIntervencionInput,
    DistritoRiesgo,
    IntervencionItem,
    UpdateIntervencionInput,
)


class InMemoryCauceRepository:
    def __init__(self) -> None:
        self.cartera: list[ClienteCarteraItem] = []
        self.distritos: list[DistritoRiesgo] = []
        self.alertas: list[AlertaItem] = []
        self.intervenciones: list[IntervencionItem] = []
        self.agencias: list[AgenciaItem] = []
        self.asesores: list[AsesorItem] = []

    async def list_cartera(
        self,
        *,
        nivel_riesgo: str | None = None,
        ubigeo: str | None = None,
        asesor_id: str | None = None,
        agencia_id: str | None = None,
        search: str | None = None,
    ) -> list[ClienteCarteraItem]:
        items = self.cartera
        if nivel_riesgo:
            items = [i for i in items if i.nivel_riesgo == nivel_riesgo]
        if ubigeo:
            items = [i for i in items if i.ubigeo == ubigeo]
        if asesor_id:
            items = [i for i in items if i.asesor_id == asesor_id]
        if agencia_id:
            items = [i for i in items if i.agencia_id == agencia_id]
        if search:
            q = search.lower()
            items = [
                i
                for i in items
                if q in i.nombre.lower() or q in i.codigo_cliente.lower() or q in i.distrito.lower()
            ]
        return items

    async def get_cliente_detalle(self, cliente_id: str) -> ClienteDetalle | None:
        match = next(
            (
                i
                for i in self.cartera
                if i.cliente_id == cliente_id or i.codigo_cliente == cliente_id
            ),
            None,
        )
        if match is None:
            return None
        return ClienteDetalle(
            cartera=match,
            tipo_persona="natural_con_negocio",
            fuente_ingreso_persona="negocio_propio",
            canal_contacto="whatsapp",
            antiguedad_negocio_meses=36,
            antiguedad_cliente_meses=24,
            num_entidades_sf=2,
            deuda_total_sf=match.saldo_capital * 1.2,
            deuda_vencida_sf=0.0,
            nuevos_creditos_3m=0,
            peor_calificacion_sf=match.calificacion_sbs,
            ventas_mensuales_est=match.cuota_mensual * 4,
            excedente_neto_mensual=match.cuota_mensual * 1.5,
        )

    async def list_distritos(self) -> list[DistritoRiesgo]:
        return list(self.distritos)

    async def list_alertas(self, *, only_unread: bool = False) -> list[AlertaItem]:
        if only_unread:
            return [a for a in self.alertas if a.leida_at is None]
        return list(self.alertas)

    async def mark_alerta_leida(self, alerta_id: str) -> AlertaItem | None:
        for idx, a in enumerate(self.alertas):
            if a.alerta_id == alerta_id:
                updated = AlertaItem(
                    alerta_id=a.alerta_id,
                    tipo=a.tipo,
                    nivel_riesgo=a.nivel_riesgo,
                    titulo=a.titulo,
                    detalle=a.detalle,
                    asesor_id=a.asesor_id,
                    cliente_id=a.cliente_id,
                    credito_id=a.credito_id,
                    ubigeo=a.ubigeo,
                    leida_at=a.leida_at or datetime.now(UTC),
                    created_at=a.created_at,
                )
                self.alertas[idx] = updated
                return updated
        return None

    async def list_intervenciones(self, *, cliente_id: str | None = None) -> list[IntervencionItem]:
        if cliente_id:
            return [i for i in self.intervenciones if i.cliente_id == cliente_id]
        return list(self.intervenciones)

    async def create_intervencion(self, payload: CreateIntervencionInput) -> IntervencionItem:
        item = IntervencionItem(
            intervencion_id=str(uuid4()),
            cliente_id=payload.cliente_id,
            credito_id=payload.credito_id,
            asesor_id=payload.asesor_id,
            cliente_nombre=None,
            codigo_cliente=None,
            asesor_nombre=None,
            fecha_alerta=datetime.now(UTC),
            nivel_riesgo_asignado=payload.nivel_riesgo_asignado,
            nivel_verificacion=payload.nivel_verificacion,
            tipo_accion=payload.tipo_accion,
            tiene_evidencia_digital=False,
            evidencias_count=0,
            estado_negocio=payload.estado_negocio,
            compromiso_pago_fecha=payload.compromiso_pago_fecha,
            resultado="pendiente",
            observaciones=payload.observaciones,
        )
        self.intervenciones.insert(0, item)
        return item

    async def update_intervencion(
        self, intervencion_id: str, payload: UpdateIntervencionInput
    ) -> IntervencionItem | None:
        for idx, i in enumerate(self.intervenciones):
            if i.intervencion_id == intervencion_id:
                updated = IntervencionItem(
                    intervencion_id=i.intervencion_id,
                    cliente_id=i.cliente_id,
                    credito_id=i.credito_id,
                    asesor_id=i.asesor_id,
                    cliente_nombre=i.cliente_nombre,
                    codigo_cliente=i.codigo_cliente,
                    asesor_nombre=i.asesor_nombre,
                    fecha_alerta=i.fecha_alerta,
                    nivel_riesgo_asignado=i.nivel_riesgo_asignado,
                    nivel_verificacion=i.nivel_verificacion,
                    tipo_accion=i.tipo_accion,
                    tiene_evidencia_digital=i.tiene_evidencia_digital,
                    evidencias_count=i.evidencias_count,
                    estado_negocio=payload.estado_negocio or i.estado_negocio,
                    compromiso_pago_fecha=payload.compromiso_pago_fecha or i.compromiso_pago_fecha,
                    resultado=payload.resultado or i.resultado,
                    observaciones=payload.observaciones or i.observaciones,
                )
                self.intervenciones[idx] = updated
                return updated
        return None

    async def list_agencias(self) -> list[AgenciaItem]:
        return list(self.agencias)

    async def list_asesores(self) -> list[AsesorItem]:
        return list(self.asesores)
