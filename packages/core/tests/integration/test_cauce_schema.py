"""CAUCE operational schema (supabase/migrations/*_cauce_schema.sql).

Every test runs inside a transaction that is rolled back, so nothing stays in the database.
Run against a local database only: pass DATABASE_URL explicitly.
"""

from collections.abc import AsyncIterator
from decimal import Decimal
from typing import Any
from uuid import UUID, uuid4

import pytest
from sqlalchemy import text
from sqlalchemy.exc import DBAPIError
from sqlalchemy.ext.asyncio import AsyncConnection, AsyncEngine

pytestmark = pytest.mark.integration

BUSINESS_TABLES = (
    "agencias",
    "asesores",
    "clientes",
    "creditos",
    "historial_pagos_mensual",
    "endeudamiento_externo",
    "intervenciones_cauce",
    "evaluaciones_riesgo",
    "alertas",
    "auditoria",
)
READABLE_CATALOGS = (
    "distritos",
    "catalogo_rubros",
    "clima_distrito_mensual",
    "tasas_provision_sbs",
)
PII_COLUMNS = {"nombre", "codigo_cliente", "documento", "direccion"}


@pytest.fixture
async def db(engine: AsyncEngine) -> AsyncIterator[AsyncConnection]:
    async with engine.connect() as conn:
        tx = await conn.begin()
        try:
            yield conn
        finally:
            await tx.rollback()


async def scalar(db: AsyncConnection, sql: str, **params: Any) -> Any:
    return (await db.execute(text(sql), params)).scalar_one()


async def seed_credit(db: AsyncConnection, *, tipo: str = "microempresa") -> tuple[UUID, UUID]:
    """One agency, advisor, client and loan in Trujillo (130101), a bodega."""
    agencia = await scalar(
        db,
        "insert into agencias (agencia_nombre, ubigeo_agencia) values ('Trujillo Centro', '130101')"
        " returning agencia_id",
    )
    asesor = await scalar(
        db,
        "insert into asesores (agencia_id, nombre) values (:a, 'Ana Asesora') returning asesor_id",
        a=agencia,
    )
    cliente = await scalar(
        db,
        """insert into clientes (codigo_cliente, nombre, tipo_persona, fuente_ingreso_persona,
             sector_economico, rubro_actividad, segmento_comercial, ubigeo,
             antiguedad_negocio_meses, antiguedad_cliente_meses, canal_contacto,
             agencia_id, asesor_id)
           values (:code, 'Rosa Quispe', 'natural_con_negocio', 'negocio_propio', 'comercio',
             'bodega_abarrotes', 'microempresa', '130101', 36, 24, 'whatsapp', :ag, :as_)
           returning cliente_id""",
        code=f"C-{uuid4().hex[:8]}",
        ag=agencia,
        as_=asesor,
    )
    credito = await scalar(
        db,
        """insert into creditos (cliente_id, tipo_credito_sbs, producto, moneda,
             monto_desembolsado, saldo_capital, cuota_mensual, tasa_interes_tea, plazo_meses,
             cuotas_pagadas, tipo_garantia_sbs, valor_garantia, fecha_desembolso,
             fecha_vencimiento, estado_credito)
           values (:c, :tipo, 'capital_trabajo', 'PEN', 5000, 4000, 500, 0.2850, 12, 2,
             'sin_garantia', 0, '2026-01-01', '2026-12-31', 'vigente')
           returning credito_id""",
        c=cliente,
        tipo=tipo,
    )
    return cliente, credito


async def add_month(
    db: AsyncConnection,
    credito: UUID,
    periodo: str,
    *,
    atraso: int = 0,
    calificacion: str = "normal",
    pagado: int = 500,
) -> None:
    await db.execute(
        text(
            """insert into historial_pagos_mensual (credito_id, periodo, saldo_cierre_mes,
                 monto_exigible_mes, monto_pagado_mes, dias_atraso, ventas_mensuales_est,
                 excedente_neto_mensual, calificacion_sbs, provision_estimada)
               values (:c, :p, 4000, 500, :pagado, :atraso, 6000, 1000, :cal, 40)"""
        ),
        {"c": credito, "p": periodo, "pagado": pagado, "atraso": atraso, "cal": calificacion},
    )


async def rejects(db: AsyncConnection, sql: str, **params: Any) -> bool:
    savepoint = await db.begin_nested()
    try:
        await db.execute(text(sql), params)
    except DBAPIError:
        await savepoint.rollback()
        return True
    await savepoint.rollback()
    return False


# --- S1/S2: keys and restrictions --------------------------------------------------------


async def test_ubigeo_and_periodo_keep_the_crossing_format(db: AsyncConnection) -> None:
    assert await rejects(
        db,
        "insert into distritos (ubigeo, nombre, provincia, departamento)"
        " values ('13010', 'x', 'x', 'x')",
    )
    assert await rejects(
        db,
        "insert into clima_distrito_mensual (ubigeo, periodo) values ('130101', '2026-13')",
    )
    assert not await rejects(
        db, "insert into clima_distrito_mensual (ubigeo, periodo) values ('130101', '2026-02')"
    )


async def test_document_restrictions_are_check_constraints(db: AsyncConnection) -> None:
    cliente, credito = await seed_credit(db)
    assert await rejects(
        db, "update creditos set monto_desembolsado = 0 where credito_id = :c", c=credito
    )
    assert await rejects(db, "update creditos set moneda = 'EUR' where credito_id = :c", c=credito)
    assert await rejects(
        db, "update clientes set tipo_persona = 'otra' where cliente_id = :c", c=cliente
    )
    assert await rejects(
        db,
        "update catalogo_rubros set sensibilidad_sequia = 6"
        " where rubro_actividad = 'bodega_abarrotes'",
    )
    assert await rejects(
        db,
        """insert into intervenciones_cauce (cliente_id, nivel_riesgo_asignado, nivel_verificacion,
             tipo_accion, resultado) values (:c, 'morado', 1, 'visita', 'pendiente')""",
        c=cliente,
    )


async def test_derived_columns_are_computed_by_the_database(db: AsyncConnection) -> None:
    await db.execute(
        text(
            """insert into catalogo_rubros (rubro_actividad, sector_economico,
                 sensibilidad_lluvia_inund, sensibilidad_bloqueo_vias, sensibilidad_sequia)
               values ('prueba_rubro', 'servicios', 2, 4, 1)"""
        )
    )
    assert (
        await scalar(
            db,
            "select dependencia_climatica_max from catalogo_rubros"
            " where rubro_actividad = 'prueba_rubro'",
        )
        == 4
    )
    _, credito = await seed_credit(db)
    await add_month(db, credito, "2026-01", pagado=200)
    await add_month(db, credito, "2026-02", pagado=0)
    await add_month(db, credito, "2026-03", pagado=500)
    flags = (
        await db.execute(
            text(
                "select periodo, pago_parcial_flag from historial_pagos_mensual"
                " where credito_id = :c order by periodo"
            ),
            {"c": credito},
        )
    ).all()
    assert [tuple(r) for r in flags] == [("2026-01", True), ("2026-02", False), ("2026-03", False)]


# --- S5: SBS rules -----------------------------------------------------------------------


@pytest.mark.parametrize(
    ("tipo", "dias", "categoria"),
    [
        ("microempresa", 8, "normal"),
        ("microempresa", 9, "cpp"),
        ("microempresa", 31, "deficiente"),
        ("microempresa", 61, "dudoso"),
        ("microempresa", 121, "perdida"),
        ("consumo_no_revolvente", 30, "cpp"),
        ("hipotecario", 30, "normal"),
        ("hipotecario", 31, "cpp"),
        ("hipotecario", 121, "dudoso"),
        ("hipotecario", 366, "perdida"),
    ],
)
async def test_sbs_category_by_days_past_due(
    db: AsyncConnection, tipo: str, dias: int, categoria: str
) -> None:
    assert await scalar(db, "select calificacion_por_atraso(:t, :d)", t=tipo, d=dias) == categoria


@pytest.mark.parametrize(
    ("tipo", "calificacion", "garantia", "valor_garantia", "provision"),
    [
        ("microempresa", "normal", "sin_garantia", 0, "10.00"),
        ("hipotecario", "normal", "preferida", 1000, "7.00"),
        ("microempresa", "cpp", "sin_garantia", 0, "50.00"),
        # 400 covered at 2.5 % + 600 uncovered at 5 %.
        ("microempresa", "cpp", "preferida", 400, "40.00"),
        ("microempresa", "perdida", "muy_rapida_realizacion", 2000, "300.00"),
        ("microempresa", "dudoso", "autoliquidable", 1000, "10.00"),
    ],
)
async def test_sbs_minimum_provision(
    db: AsyncConnection,
    tipo: str,
    calificacion: str,
    garantia: str,
    valor_garantia: int,
    provision: str,
) -> None:
    value = await scalar(
        db,
        "select provision_sbs(:t, :c, :g, 1000, :v)",
        t=tipo,
        c=calificacion,
        g=garantia,
        v=valor_garantia,
    )
    assert value == Decimal(provision)


# --- S3: analytic dataset ----------------------------------------------------------------


async def test_training_dataset_target_and_features(db: AsyncConnection) -> None:
    cliente, credito = await seed_credit(db)
    await db.execute(text("update distritos set mm_riesgo_nivel = 4 where ubigeo = '130101'"))
    await db.execute(
        text(
            """insert into clima_distrito_mensual (ubigeo, periodo, prob_emergencia_climatica)
               values ('130101', '2026-02', 0.5)"""
        )
    )
    await add_month(db, credito, "2026-01")
    await add_month(db, credito, "2026-02", pagado=250)
    await add_month(db, credito, "2026-03", atraso=12, calificacion="cpp")
    await add_month(db, credito, "2026-04")
    await add_month(db, credito, "2026-05")
    rows = {
        r["periodo"]: r
        for r in (
            await db.execute(
                text("select * from v_dataset_entrenamiento where credito_id = :c"), {"c": credito}
            )
        ).mappings()
    }
    # Deterioration in 2026-03 marks the two months before it; the last two months lack t+2.
    assert {p: r["deterioro_60d"] for p, r in rows.items()} == {
        "2026-01": 1,
        "2026-02": 1,
        "2026-03": 0,
        "2026-04": None,
        "2026-05": None,
    }
    feb = rows["2026-02"]
    assert feb["cliente_id"] == cliente and feb["ubigeo"] == "130101"
    assert feb["ratio_pago_mes"] == pytest.approx(0.5)
    assert feb["pagos_parciales_3m"] == 1
    assert feb["prob_emergencia_climatica"] == pytest.approx(0.5)
    # bodega_abarrotes: sensibilidad_lluvia_inund 4, sensibilidad_bloqueo_vias 4.
    assert feb["inter_clima_rubro_lluvia"] == pytest.approx(2.0)
    assert feb["inter_huaico_rubro_vias"] == 16
    assert rows["2026-04"]["dias_atraso_max_3m"] == 12
    assert rows["2026-03"]["calificacion_sbs_num"] == 1
    assert rows["2026-01"]["split"] in {"train", "val", "test"}
    assert len({r["split"] for r in rows.values()}) == 1


async def test_training_dataset_has_no_personal_data(db: AsyncConnection) -> None:
    columns = set(
        (
            await db.execute(
                text(
                    "select column_name from information_schema.columns"
                    " where table_schema = 'public' and table_name = 'v_dataset_entrenamiento'"
                )
            )
        ).scalars()
    )
    assert columns, "v_dataset_entrenamiento is missing"
    assert not columns & PII_COLUMNS


# --- S4: module support ------------------------------------------------------------------


async def test_current_portfolio_view_uses_the_latest_month_and_score(db: AsyncConnection) -> None:
    _, credito = await seed_credit(db)
    await add_month(db, credito, "2026-01")
    await add_month(db, credito, "2026-02", atraso=15, calificacion="cpp")
    await db.execute(
        text(
            """insert into evaluaciones_riesgo (credito_id, periodo, prob_deterioro_60d,
                 nivel_riesgo,
                 factores, modelo_version)
               values (:c, '2026-01', 0.10, 'verde', '[]', 'v1'),
                      (:c, '2026-02', 0.72, 'naranja',
                       '[{"factor": "lluvia_anom_lag1_mm", "peso": 0.4}]', 'v1')"""
        ),
        {"c": credito},
    )
    row = (
        (
            await db.execute(
                text("select * from v_cartera_actual where credito_id = :c"), {"c": credito}
            )
        )
        .mappings()
        .one()
    )
    assert row["periodo"] == "2026-02" and row["dias_atraso"] == 15
    assert row["nivel_riesgo"] == "naranja"
    assert row["provision_minima_sbs"] == Decimal("200.00")  # 4000 x 5 % (cpp, no guarantee)


async def test_evidence_can_belong_to_an_intervention(db: AsyncConnection) -> None:
    cliente, credito = await seed_credit(db)
    intervencion = await scalar(
        db,
        """insert into intervenciones_cauce (cliente_id, credito_id, nivel_riesgo_asignado,
             nivel_verificacion, tipo_accion, resultado)
           values (:c, :cr, 'amarillo', 2, 'visita', 'pendiente') returning intervencion_id""",
        c=cliente,
        cr=credito,
    )
    await db.execute(
        text(
            """insert into evidence (id, kind, status, client_code, storage_path, content_type,
                 intervencion_id)
               values (:id, 'photo', 'stored', 'C-1', :path, 'image/jpeg', :i)"""
        ),
        {"id": uuid4(), "path": f"evidence/uploads/{uuid4()}.jpg", "i": intervencion},
    )
    assert (
        await scalar(
            db,
            "select tiene_evidencia_digital_total from v_intervenciones where intervencion_id = :i",
            i=intervencion,
        )
        is True
    )


async def test_changes_to_clients_are_audited_with_the_actor(db: AsyncConnection) -> None:
    actor = uuid4()
    await db.execute(text("select set_config('app.user_id', :a, true)"), {"a": str(actor)})
    cliente, _ = await seed_credit(db)
    await db.execute(
        text("update clientes set canal_contacto = 'sms' where cliente_id = :c"), {"c": cliente}
    )
    rows = (
        await db.execute(
            text(
                "select operacion, actor_id, antes ->> 'canal_contacto',"
                " despues ->> 'canal_contacto'"
                " from auditoria where tabla = 'clientes' and registro_id = :c order by id"
            ),
            {"c": str(cliente)},
        )
    ).all()
    assert [tuple(r) for r in rows] == [
        ("INSERT", actor, None, "whatsapp"),
        ("UPDATE", actor, "whatsapp", "sms"),
    ]


# --- S6: access --------------------------------------------------------------------------


async def test_client_data_is_closed_to_direct_access(db: AsyncConnection) -> None:
    rows = (
        await db.execute(
            text(
                """select c.relname, c.relrowsecurity, count(p.policyname)
                   from pg_class c join pg_namespace n on n.oid = c.relnamespace
                   left join pg_policies p on p.schemaname = 'public' and p.tablename = c.relname
                   where n.nspname = 'public' and c.relname = any(:names)
                   group by c.relname, c.relrowsecurity"""
            ),
            {"names": list(BUSINESS_TABLES + READABLE_CATALOGS)},
        )
    ).all()
    state = {name: (rls, policies) for name, rls, policies in rows}
    assert {t: state.get(t) for t in BUSINESS_TABLES} == {t: (True, 0) for t in BUSINESS_TABLES}
    assert {t: state.get(t) for t in READABLE_CATALOGS} == {t: (True, 1) for t in READABLE_CATALOGS}


# --- Verifier probes ---------------------------------------------------------------------


@pytest.mark.parametrize(
    ("tipo", "dias"), [("microempresa", None), ("microempresa", -1), (None, 5)]
)
async def test_sbs_category_is_unknown_for_missing_or_negative_days(
    db: AsyncConnection, tipo: str | None, dias: int | None
) -> None:
    assert (
        await scalar(
            db,
            "select calificacion_por_atraso(cast(:t as text), cast(:d as integer))",
            t=tipo,
            d=dias,
        )
        is None
    )


async def test_sbs_provision_is_unknown_without_a_balance(db: AsyncConnection) -> None:
    assert (
        await scalar(db, "select provision_sbs('microempresa', 'normal', 'sin_garantia', null, 0)")
        is None
    )


async def test_training_target_treats_a_missing_month_as_unknown(db: AsyncConnection) -> None:
    _, credito = await seed_credit(db)
    await add_month(db, credito, "2026-01")
    await add_month(db, credito, "2026-02")
    # 2026-03 missing.
    await add_month(db, credito, "2026-04", atraso=5)
    await add_month(db, credito, "2026-05", atraso=9)
    await add_month(db, credito, "2026-06", calificacion="cpp")
    rows = (
        await db.execute(
            text(
                "select periodo, deterioro_60d from v_dataset_entrenamiento where credito_id = :c"
            ),
            {"c": credito},
        )
    ).all()
    assert dict(tuple(r) for r in rows) == {
        "2026-01": None,  # t+2 is the gap
        "2026-02": None,  # t+1 is the gap
        "2026-04": 1,  # 9 days at t+1
        "2026-05": 1,  # normal -> cpp at t+1
        "2026-06": None,  # t+1 and t+2 not observed
    }


async def test_signed_in_users_read_catalogs_but_not_client_data(db: AsyncConnection) -> None:
    await seed_credit(db)
    await db.execute(text("set local role authenticated"))
    assert await scalar(db, "select count(*) from distritos") == 11
    for relation in (
        "clientes",
        "creditos",
        "v_cartera_actual",
        "v_dataset_entrenamiento",
        "v_intervenciones",
        "auditoria",
    ):
        assert await scalar(db, f"select count(*) from {relation}") == 0, relation


async def test_audit_falls_back_to_the_jwt_user_and_records_deletes(
    db: AsyncConnection,
) -> None:
    cliente = await scalar(
        db,
        """insert into clientes (codigo_cliente, tipo_persona, fuente_ingreso_persona,
             sector_economico, rubro_actividad, segmento_comercial, ubigeo)
           values (:code, 'natural_con_negocio', 'negocio_propio', 'comercio',
             'bodega_abarrotes', 'microempresa', '130101')
           returning cliente_id""",
        code=f"A-{uuid4().hex[:8]}",
    )
    user = uuid4()
    await db.execute(text("select set_config('request.jwt.claim.sub', :s, true)"), {"s": str(user)})
    await db.execute(text("delete from clientes where cliente_id = :c"), {"c": cliente})
    row = (
        await db.execute(
            text(
                "select actor_id, antes is not null, despues is null from auditoria"
                " where tabla = 'clientes' and registro_id = :c and operacion = 'DELETE'"
            ),
            {"c": str(cliente)},
        )
    ).one()
    assert tuple(row) == (user, True, True)
