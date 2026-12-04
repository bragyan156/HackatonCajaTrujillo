"""SQLAlchemy / asyncpg repository implementation for CAUCE."""

import json
from typing import Any

from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from core.modules.cauce.domain.entities import (
    AgenciaItem,
    AlertaItem,
    AsesorItem,
    ClienteCarteraItem,
    ClienteDetalle,
    CreateIntervencionInput,
    DistritoRiesgo,
    FactorRiesgo,
    IntervencionItem,
    UpdateIntervencionInput,
)


def _parse_factores(raw: Any) -> list[FactorRiesgo]:
    items = json.loads(raw) if isinstance(raw, str) else (raw or [])
    return [
        FactorRiesgo(
            factor=str(item.get("factor", "")),
            peso=float(item.get("peso", 0.0)),
            valor=item.get("valor"),
        )
        for item in items
        if isinstance(item, dict)
    ]


def _to_cartera_item(row: Any) -> ClienteCarteraItem:
    return ClienteCarteraItem(
        credito_id=str(row["credito_id"]),
        cliente_id=str(row["cliente_id"]),
        codigo_cliente=str(row["codigo_cliente"]),
        nombre=str(row["nombre"] or row["codigo_cliente"]),
        tipo_credito_sbs=str(row["tipo_credito_sbs"]),
        producto=str(row["producto"]),
        sector_economico=str(row["sector_economico"]),
        rubro_actividad=str(row["rubro_actividad"]),
        dependencia_climatica_max=int(row["dependencia_climatica_max"] or 1),
        ubigeo=str(row["ubigeo"]),
        distrito=str(row["distrito"]),
        provincia=str(row["provincia"]),
        latitud=float(row["latitud"]) if row["latitud"] is not None else None,
        longitud=float(row["longitud"]) if row["longitud"] is not None else None,
        agencia_id=str(row["agencia_id"]) if row["agencia_id"] is not None else None,
        agencia_nombre=str(row["agencia_nombre"]) if row["agencia_nombre"] is not None else None,
        asesor_id=str(row["asesor_id"]) if row["asesor_id"] is not None else None,
        asesor_nombre=str(row["asesor_nombre"]) if row["asesor_nombre"] is not None else None,
        saldo_capital=float(row["saldo_capital"] or 0.0),
        cuota_mensual=float(row["cuota_mensual"] or 0.0),
        dias_atraso=int(row["dias_atraso"] or 0),
        calificacion_sbs=str(row["calificacion_sbs"] or "normal"),
        provision_actual=float(row["provision_minima_sbs"] or row["provision_estimada"] or 0.0),
        tipo_garantia_sbs=str(row["tipo_garantia_sbs"] or "sin_garantia"),
        valor_garantia=float(row["valor_garantia"] or 0.0),
        es_reprogramado=bool(row["es_reprogramado"]),
        es_refinanciado=bool(row["es_refinanciado"]),
        prob_deterioro_60d=float(row["prob_deterioro_60d"] or 0.0),
        prob_deterioro_30d=float(row["prob_deterioro_30d"] or 0.0),
        nivel_riesgo=str(row["nivel_riesgo"] or "verde"),
        perdida_esperada=float(row["perdida_esperada"] or 0.0),
        prob_emergencia_climatica=float(row["prob_emergencia_climatica"] or 0.0),
        factores=_parse_factores(row["factores"]),
        estado_gestion=str(row["estado_gestion"] or "pendiente"),
    )


class SqlAlchemyCauceRepository:
    """Queries CAUCE views and operational tables in Postgres."""

    def __init__(self, session_factory: async_sessionmaker[AsyncSession]) -> None:
        self._sessions = session_factory

    async def list_cartera(
        self,
        *,
        nivel_riesgo: str | None = None,
        ubigeo: str | None = None,
        asesor_id: str | None = None,
        agencia_id: str | None = None,
        search: str | None = None,
    ) -> list[ClienteCarteraItem]:
        clauses: list[str] = []
        params: dict[str, Any] = {}
        if nivel_riesgo:
            clauses.append("v.nivel_riesgo = :nivel_riesgo")
            params["nivel_riesgo"] = nivel_riesgo
        if ubigeo:
            clauses.append("v.ubigeo = :ubigeo")
            params["ubigeo"] = ubigeo
        if asesor_id:
            clauses.append("v.asesor_id = cast(:asesor_id as uuid)")
            params["asesor_id"] = asesor_id
        if agencia_id:
            clauses.append("v.agencia_id = cast(:agencia_id as uuid)")
            params["agencia_id"] = agencia_id
        if search:
            clauses.append(
                "(v.nombre ilike :search or v.codigo_cliente ilike :search "
                "or v.distrito ilike :search)"
            )
            params["search"] = f"%{search}%"

        where = ("where " + " and ".join(clauses)) if clauses else ""
        sql = text(
            f"""
            select
              v.*,
              cr.cuota_mensual,
              ev.prob_deterioro_30d,
              coalesce(clm.prob_emergencia_climatica, 0.0) as prob_emergencia_climatica,
              coalesce(
                (
                  select case
                    when i.resultado = 'efectiva' then 'cerrado'
                    when i.resultado = 'pendiente' and i.tipo_accion = 'visita' then 'en-evaluacion'
                    when i.resultado = 'pendiente' then 'contactado'
                    else 'pendiente'
                  end
                  from public.intervenciones_cauce i
                  where i.cliente_id = v.cliente_id
                  order by i.fecha_alerta desc
                  limit 1
                ),
                'pendiente'
              ) as estado_gestion
            from public.v_cartera_actual v
            join public.creditos cr on cr.credito_id = v.credito_id
            left join public.evaluaciones_riesgo ev
              on ev.credito_id = v.credito_id and ev.periodo = v.periodo_evaluacion
            left join lateral (
              select c.prob_emergencia_climatica
              from public.clima_distrito_mensual c
              where c.ubigeo = v.ubigeo
              order by c.periodo desc
              limit 1
            ) clm on true
            {where}
            order by v.prob_deterioro_60d desc nulls last, v.saldo_capital desc
            """
        )
        async with self._sessions() as session:
            result = await session.execute(sql, params)
            return [_to_cartera_item(r) for r in result.mappings().all()]

    async def get_cliente_detalle(self, cliente_id: str) -> ClienteDetalle | None:
        items = await self.list_cartera()
        match = next(
            (i for i in items if i.cliente_id == cliente_id or i.codigo_cliente == cliente_id),
            None,
        )
        if match is None:
            return None

        sql = text(
            """
            select
              cl.tipo_persona,
              cl.fuente_ingreso_persona,
              cl.canal_contacto,
              cl.antiguedad_negocio_meses,
              cl.antiguedad_cliente_meses,
              coalesce(ee.num_entidades_sf, 0) as num_entidades_sf,
              coalesce(ee.deuda_total_sf, 0) as deuda_total_sf,
              coalesce(ee.deuda_vencida_sf, 0) as deuda_vencida_sf,
              coalesce(ee.nuevos_creditos_3m, 0) as nuevos_creditos_3m,
              ee.peor_calificacion_sf,
              hp.ventas_mensuales_est,
              hp.excedente_neto_mensual
            from public.clientes cl
            left join lateral (
              select * from public.endeudamiento_externo e
              where e.cliente_id = cl.cliente_id
              order by e.periodo desc
              limit 1
            ) ee on true
            left join lateral (
              select h.ventas_mensuales_est, h.excedente_neto_mensual
              from public.historial_pagos_mensual h
              where h.credito_id = cast(:credito_id as uuid)
              order by h.periodo desc
              limit 1
            ) hp on true
            where cl.cliente_id = cast(:cliente_id as uuid)
            """
        )
        async with self._sessions() as session:
            row = (
                (
                    await session.execute(
                        sql, {"cliente_id": match.cliente_id, "credito_id": match.credito_id}
                    )
                )
                .mappings()
                .first()
            )
            if row is None:
                return None
            return ClienteDetalle(
                cartera=match,
                tipo_persona=str(row["tipo_persona"]),
                fuente_ingreso_persona=str(row["fuente_ingreso_persona"]),
                canal_contacto=str(row["canal_contacto"]) if row["canal_contacto"] else None,
                antiguedad_negocio_meses=int(row["antiguedad_negocio_meses"]),
                antiguedad_cliente_meses=int(row["antiguedad_cliente_meses"]),
                num_entidades_sf=int(row["num_entidades_sf"]),
                deuda_total_sf=float(row["deuda_total_sf"]),
                deuda_vencida_sf=float(row["deuda_vencida_sf"]),
                nuevos_creditos_3m=int(row["nuevos_creditos_3m"]),
                peor_calificacion_sf=(
                    str(row["peor_calificacion_sf"]) if row["peor_calificacion_sf"] else None
                ),
                ventas_mensuales_est=(
                    float(row["ventas_mensuales_est"])
                    if row["ventas_mensuales_est"] is not None
                    else None
                ),
                excedente_neto_mensual=(
                    float(row["excedente_neto_mensual"])
                    if row["excedente_neto_mensual"] is not None
                    else None
                ),
            )

    async def list_distritos(self) -> list[DistritoRiesgo]:
        sql = text(
            """
            select
              d.ubigeo,
              d.nombre,
              d.provincia,
              d.departamento,
              d.latitud,
              d.longitud,
              d.inund_riesgo_nivel,
              d.mm_riesgo_nivel,
              d.vias_km,
              coalesce(c.prob_emergencia_climatica, 0.0) as prob_emergencia_climatica,
              c.lluvia_anom_lag1_mm,
              c.lluvia_3m_mm,
              c.icen_lag1,
              coalesce(c.nino_costero, false) as nino_costero,
              count(distinct cl.cliente_id)::int as clientes_expuestos,
              coalesce(sum(cr.saldo_capital), 0)::float8 as saldo_expuesto
            from public.distritos d
            left join lateral (
              select * from public.clima_distrito_mensual cm
              where cm.ubigeo = d.ubigeo
              order by cm.periodo desc
              limit 1
            ) c on true
            left join public.clientes cl on cl.ubigeo = d.ubigeo
            left join public.creditos cr on cr.cliente_id = cl.cliente_id
            group by
              d.ubigeo, d.nombre, d.provincia, d.departamento, d.latitud, d.longitud,
              d.inund_riesgo_nivel, d.mm_riesgo_nivel, d.vias_km,
              c.prob_emergencia_climatica, c.lluvia_anom_lag1_mm, c.lluvia_3m_mm,
              c.icen_lag1, c.nino_costero
            order by prob_emergencia_climatica desc, d.nombre asc
            """
        )
        async with self._sessions() as session:
            rows = (await session.execute(sql)).mappings().all()
            return [
                DistritoRiesgo(
                    ubigeo=str(r["ubigeo"]),
                    nombre=str(r["nombre"]),
                    provincia=str(r["provincia"]),
                    departamento=str(r["departamento"]),
                    latitud=float(r["latitud"]) if r["latitud"] is not None else None,
                    longitud=float(r["longitud"]) if r["longitud"] is not None else None,
                    inund_riesgo_nivel=(
                        int(r["inund_riesgo_nivel"])
                        if r["inund_riesgo_nivel"] is not None
                        else None
                    ),
                    mm_riesgo_nivel=(
                        int(r["mm_riesgo_nivel"]) if r["mm_riesgo_nivel"] is not None else None
                    ),
                    vias_km=float(r["vias_km"]) if r["vias_km"] is not None else None,
                    prob_emergencia_climatica=float(r["prob_emergencia_climatica"]),
                    lluvia_anom_lag1_mm=(
                        float(r["lluvia_anom_lag1_mm"])
                        if r["lluvia_anom_lag1_mm"] is not None
                        else None
                    ),
                    lluvia_3m_mm=(
                        float(r["lluvia_3m_mm"]) if r["lluvia_3m_mm"] is not None else None
                    ),
                    icen_lag1=float(r["icen_lag1"]) if r["icen_lag1"] is not None else None,
                    nino_costero=bool(r["nino_costero"]),
                    clientes_expuestos=int(r["clientes_expuestos"]),
                    saldo_expuesto=float(r["saldo_expuesto"]),
                )
                for r in rows
            ]

    async def list_alertas(self, *, only_unread: bool = False) -> list[AlertaItem]:
        where = "where leida_at is null" if only_unread else ""
        sql = text(
            f"""
            select
              alerta_id, tipo, nivel_riesgo, titulo, detalle, asesor_id,
              cliente_id, credito_id, ubigeo, leida_at, created_at
            from public.alertas
            {where}
            order by created_at desc
            """
        )
        async with self._sessions() as session:
            rows = (await session.execute(sql)).mappings().all()
            return [
                AlertaItem(
                    alerta_id=str(r["alerta_id"]),
                    tipo=str(r["tipo"]),
                    nivel_riesgo=str(r["nivel_riesgo"]) if r["nivel_riesgo"] else None,
                    titulo=str(r["titulo"]),
                    detalle=str(r["detalle"]) if r["detalle"] else None,
                    asesor_id=str(r["asesor_id"]) if r["asesor_id"] else None,
                    cliente_id=str(r["cliente_id"]) if r["cliente_id"] else None,
                    credito_id=str(r["credito_id"]) if r["credito_id"] else None,
                    ubigeo=str(r["ubigeo"]) if r["ubigeo"] else None,
                    leida_at=r["leida_at"],
                    created_at=r["created_at"],
                )
                for r in rows
            ]

    async def mark_alerta_leida(self, alerta_id: str) -> AlertaItem | None:
        sql = text(
            """
            update public.alertas
            set leida_at = coalesce(leida_at, now())
            where alerta_id = cast(:alerta_id as uuid)
            returning alerta_id, tipo, nivel_riesgo, titulo, detalle, asesor_id,
              cliente_id, credito_id, ubigeo, leida_at, created_at
            """
        )
        async with self._sessions() as session:
            row = (await session.execute(sql, {"alerta_id": alerta_id})).mappings().first()
            await session.commit()
            if row is None:
                return None
            return AlertaItem(
                alerta_id=str(row["alerta_id"]),
                tipo=str(row["tipo"]),
                nivel_riesgo=str(row["nivel_riesgo"]) if row["nivel_riesgo"] else None,
                titulo=str(row["titulo"]),
                detalle=str(row["detalle"]) if row["detalle"] else None,
                asesor_id=str(row["asesor_id"]) if row["asesor_id"] else None,
                cliente_id=str(row["cliente_id"]) if row["cliente_id"] else None,
                credito_id=str(row["credito_id"]) if row["credito_id"] else None,
                ubigeo=str(row["ubigeo"]) if row["ubigeo"] else None,
                leida_at=row["leida_at"],
                created_at=row["created_at"],
            )

    async def list_intervenciones(self, *, cliente_id: str | None = None) -> list[IntervencionItem]:
        where = "where cliente_id = cast(:cliente_id as uuid)" if cliente_id else ""
        params: dict[str, Any] = {"cliente_id": cliente_id} if cliente_id else {}
        sql = text(
            f"""
            select
              intervencion_id, cliente_id, credito_id, asesor_id,
              cliente_nombre, codigo_cliente, asesor_nombre,
              fecha_alerta, nivel_riesgo_asignado, nivel_verificacion,
              tipo_accion, tiene_evidencia_digital_total, evidencias,
              estado_negocio, compromiso_pago_fecha, resultado, observaciones
            from public.v_intervenciones
            {where}
            order by fecha_alerta desc
            """
        )
        async with self._sessions() as session:
            rows = (await session.execute(sql, params)).mappings().all()
            return [
                IntervencionItem(
                    intervencion_id=str(r["intervencion_id"]),
                    cliente_id=str(r["cliente_id"]),
                    credito_id=str(r["credito_id"]) if r["credito_id"] else None,
                    asesor_id=str(r["asesor_id"]) if r["asesor_id"] else None,
                    cliente_nombre=str(r["cliente_nombre"]) if r["cliente_nombre"] else None,
                    codigo_cliente=str(r["codigo_cliente"]) if r["codigo_cliente"] else None,
                    asesor_nombre=str(r["asesor_nombre"]) if r["asesor_nombre"] else None,
                    fecha_alerta=r["fecha_alerta"],
                    nivel_riesgo_asignado=str(r["nivel_riesgo_asignado"]),
                    nivel_verificacion=int(r["nivel_verificacion"]),
                    tipo_accion=str(r["tipo_accion"]),
                    tiene_evidencia_digital=bool(r["tiene_evidencia_digital_total"]),
                    evidencias_count=int(r["evidencias"] or 0),
                    estado_negocio=str(r["estado_negocio"]) if r["estado_negocio"] else None,
                    compromiso_pago_fecha=r["compromiso_pago_fecha"],
                    resultado=str(r["resultado"]),
                    observaciones=str(r["observaciones"]) if r["observaciones"] else None,
                )
                for r in rows
            ]

    async def create_intervencion(self, payload: CreateIntervencionInput) -> IntervencionItem:
        sql = text(
            """
            insert into public.intervenciones_cauce (
              cliente_id, credito_id, asesor_id, nivel_riesgo_asignado,
              nivel_verificacion, tipo_accion, estado_negocio, compromiso_pago_fecha, observaciones
            )
            values (
              cast(:cliente_id as uuid),
              cast(:credito_id as uuid),
              cast(:asesor_id as uuid),
              :nivel_riesgo_asignado,
              :nivel_verificacion,
              :tipo_accion,
              :estado_negocio,
              :compromiso_pago_fecha,
              :observaciones
            )
            returning intervencion_id
            """
        )
        async with self._sessions() as session:
            row = (
                (
                    await session.execute(
                        sql,
                        {
                            "cliente_id": payload.cliente_id,
                            "credito_id": payload.credito_id,
                            "asesor_id": payload.asesor_id,
                            "nivel_riesgo_asignado": payload.nivel_riesgo_asignado,
                            "nivel_verificacion": payload.nivel_verificacion,
                            "tipo_accion": payload.tipo_accion,
                            "estado_negocio": payload.estado_negocio,
                            "compromiso_pago_fecha": payload.compromiso_pago_fecha,
                            "observaciones": payload.observaciones,
                        },
                    )
                )
                .mappings()
                .one()
            )
            await session.commit()
            created_id = str(row["intervencion_id"])
        items = await self.list_intervenciones(cliente_id=payload.cliente_id)
        for item in items:
            if item.intervencion_id == created_id:
                return item
        return items[0]

    async def update_intervencion(
        self, intervencion_id: str, payload: UpdateIntervencionInput
    ) -> IntervencionItem | None:
        sets: list[str] = []
        params: dict[str, Any] = {"intervencion_id": intervencion_id}
        if payload.resultado is not None:
            sets.append("resultado = :resultado")
            params["resultado"] = payload.resultado
        if payload.estado_negocio is not None:
            sets.append("estado_negocio = :estado_negocio")
            params["estado_negocio"] = payload.estado_negocio
        if payload.observaciones is not None:
            sets.append("observaciones = :observaciones")
            params["observaciones"] = payload.observaciones
        if payload.compromiso_pago_fecha is not None:
            sets.append("compromiso_pago_fecha = :compromiso_pago_fecha")
            params["compromiso_pago_fecha"] = payload.compromiso_pago_fecha
        if not sets:
            items = await self.list_intervenciones()
            return next((i for i in items if i.intervencion_id == intervencion_id), None)

        sql = text(
            f"""
            update public.intervenciones_cauce
            set {", ".join(sets)}
            where intervencion_id = cast(:intervencion_id as uuid)
            returning intervencion_id
            """
        )
        async with self._sessions() as session:
            row = (await session.execute(sql, params)).mappings().first()
            await session.commit()
            if row is None:
                return None
        items = await self.list_intervenciones()
        return next((i for i in items if i.intervencion_id == intervencion_id), None)

    async def list_agencias(self) -> list[AgenciaItem]:
        sql = text(
            """
            select
              ag.agencia_id,
              ag.agencia_nombre,
              ag.ubigeo_agencia,
              count(distinct v.cliente_id)::int as total_clientes,
              count(distinct v.cliente_id) filter (
                where v.nivel_riesgo in ('rojo', 'naranja')
              )::int as clientes_criticos,
              coalesce(sum(v.saldo_capital), 0)::float8 as saldo_total,
              coalesce(
                sum(v.saldo_capital) filter (where v.nivel_riesgo in ('rojo', 'naranja')), 0
              )::float8 as saldo_en_riesgo
            from public.agencias ag
            left join public.v_cartera_actual v on v.agencia_id = ag.agencia_id
            group by ag.agencia_id, ag.agencia_nombre, ag.ubigeo_agencia
            order by saldo_en_riesgo desc, ag.agencia_nombre asc
            """
        )
        async with self._sessions() as session:
            rows = (await session.execute(sql)).mappings().all()
            return [
                AgenciaItem(
                    agencia_id=str(r["agencia_id"]),
                    agencia_nombre=str(r["agencia_nombre"]),
                    ubigeo_agencia=str(r["ubigeo_agencia"]),
                    total_clientes=int(r["total_clientes"]),
                    clientes_criticos=int(r["clientes_criticos"]),
                    saldo_total=float(r["saldo_total"]),
                    saldo_en_riesgo=float(r["saldo_en_riesgo"]),
                )
                for r in rows
            ]

    async def list_asesores(self) -> list[AsesorItem]:
        sql = text(
            """
            select
              a.asesor_id,
              a.agencia_id,
              a.nombre,
              a.activo,
              count(distinct v.cliente_id)::int as total_clientes,
              count(distinct v.cliente_id) filter (
                where v.nivel_riesgo in ('rojo', 'naranja')
              )::int as clientes_criticos,
              count(distinct i.intervencion_id) filter (
                where i.resultado = 'pendiente'
              )::int as intervenciones_pendientes
            from public.asesores a
            left join public.v_cartera_actual v on v.asesor_id = a.asesor_id
            left join public.intervenciones_cauce i on i.asesor_id = a.asesor_id
            group by a.asesor_id, a.agencia_id, a.nombre, a.activo
            order by clientes_criticos desc, a.nombre asc
            """
        )
        async with self._sessions() as session:
            rows = (await session.execute(sql)).mappings().all()
            return [
                AsesorItem(
                    asesor_id=str(r["asesor_id"]),
                    agencia_id=str(r["agencia_id"]),
                    nombre=str(r["nombre"]),
                    activo=bool(r["activo"]),
                    total_clientes=int(r["total_clientes"]),
                    clientes_criticos=int(r["clientes_criticos"]),
                    intervenciones_pendientes=int(r["intervenciones_pendientes"]),
                )
                for r in rows
            ]
