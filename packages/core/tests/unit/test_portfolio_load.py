"""Loading the synthetic portfolio into the CAUCE schema: rules, parquet source and service."""

import json
from datetime import date
from pathlib import Path
from uuid import UUID

import polars as pl
import pytest

from core.modules.portfolio import (
    CarteraLoadService,
    CarteraRows,
    ParquetCarteraSource,
    load_rules,
)

# --- rules -----------------------------------------------------------------------------


def test_stable_ids_are_deterministic_and_kind_scoped() -> None:
    a = load_rules.stable_id("cliente", "CL000001")
    assert isinstance(a, UUID)
    assert a == load_rules.stable_id("cliente", "CL000001")
    assert a != load_rules.stable_id("credito", "CL000001")


def test_enum_translations_match_the_schema_checks() -> None:
    assert load_rules.TIPO_PERSONA == {
        "natural_con_negocio": "natural_con_negocio",
        "dependiente": "natural_dependiente",
        "empresa": "juridica",
    }
    assert load_rules.FUENTE_INGRESO["empleo_privado"] == "dependiente_privado"
    assert load_rules.FUENTE_INGRESO["empleo_publico"] == "dependiente_publico"
    assert load_rules.CALIFICACION_SBS["Pérdida"] == "perdida"
    assert load_rules.CALIFICACION_SBS["CPP"] == "cpp"
    assert load_rules.NIVEL_RIESGO == {
        "critico": "rojo",
        "alto": "naranja",
        "medio": "amarillo",
        "bajo": "verde",
    }


def test_every_portfolio_rubro_has_a_catalog_code() -> None:
    new = {r.codigo for r in load_rules.RUBROS.values() if r.nuevo}
    assert new == {
        "calzado_cuero",
        "cultivo_cana",
        "cultivo_hortalizas",
        "ferreteria",
        "pesca_artesanal",
    }
    assert load_rules.RUBROS["cultivo de arroz"].codigo == "cultivo_arroz"
    for rubro in load_rules.RUBROS.values():
        if rubro.nuevo:
            assert rubro.sector in load_rules.SECTORES
            assert all(1 <= s <= 5 for s in rubro.sensibilidad)


@pytest.mark.parametrize(
    ("tipo_credito", "tipo_persona", "segmento", "producto"),
    [
        ("microempresa", "natural_con_negocio", "microempresa", "capital_trabajo"),
        ("pequena_empresa", "juridica", "pequena_empresa", "capital_trabajo"),
        ("mediana_empresa", "juridica", "pequena_empresa", "capital_trabajo"),
        ("consumo_no_revolvente", "natural_dependiente", "consumo", "personal"),
        ("consumo_revolvente", "natural_dependiente", "consumo", "personal"),
        ("hipotecario", "natural_dependiente", "consumo", "activo_fijo"),
    ],
)
def test_segment_and_product_follow_the_credit_type(
    tipo_credito: str, tipo_persona: str, segmento: str, producto: str
) -> None:
    assert load_rules.segmento(tipo_credito, tipo_persona) == segmento
    assert load_rules.producto(tipo_credito) == producto


def test_segment_without_credits_follows_the_person_type() -> None:
    assert load_rules.segmento(None, "natural_con_negocio") == "microempresa"
    assert load_rules.segmento(None, "juridica") == "pequena_empresa"
    assert load_rules.segmento(None, "natural_dependiente") == "consumo"


def test_guarantee_is_the_largest_amount_and_the_value_their_sum() -> None:
    assert load_rules.garantia(0.0, 0.0, 0.0) == ("sin_garantia", 0.0)
    assert load_rules.garantia(500.0, 200.0, 0.0) == ("preferida", 700.0)
    assert load_rules.garantia(0.0, 10.0, 90.0) == ("autoliquidable", 100.0)
    assert load_rules.garantia(0.0, 50.0, 0.0) == ("muy_rapida_realizacion", 50.0)


def test_month_arithmetic() -> None:
    assert load_rules.primer_dia("2025-08") == date(2025, 8, 1)
    assert load_rules.sumar_meses("2025-08", 15) == date(2026, 11, 1)
    assert load_rules.meses_entre("2024-11", "2025-12") == 13
    assert load_rules.meses_entre("2025-12", "2024-11") == 0


@pytest.mark.parametrize(
    ("ultimo", "dias", "estado"),
    [
        ("2025-12", 0, "vigente"),
        ("2025-12", 30, "vigente"),
        ("2025-12", 31, "vencido"),
        ("2025-06", 0, "cancelado"),
        ("2025-06", 400, "castigado"),
    ],
)
def test_credit_state_from_its_last_month(ultimo: str, dias: int, estado: str) -> None:
    assert load_rules.estado_credito(ultimo, "2025-12", dias) == estado


@pytest.mark.parametrize(
    ("dias", "previos", "pagado"),
    [(0, 0, 100.0), (5, 20, 100.0), (30, 0, 0.0), (10, 5, 50.0)],
)
def test_amount_paid_from_the_change_in_days_past_due(
    dias: int, previos: int, pagado: float
) -> None:
    assert load_rules.monto_pagado(100.0, dias, previos) == pagado


# --- parquet source --------------------------------------------------------------------


def _write_fixture(root: Path) -> tuple[Path, Path, Path]:
    cartera = root / "cartera"
    forecast = root / "forecast"
    cartera.mkdir()
    forecast.mkdir()
    pl.DataFrame(
        {"asesor_id": ["AS-1301-01"], "agencia_id": ["AG-1301"], "nombre_asesor": ["Ana Ruiz"]}
    ).write_parquet(cartera / "asesores.parquet")
    pl.DataFrame(
        {
            "cliente_id": ["CL000001", "CL000002"],
            "nombre_cliente": ["Rosa Quispe", "Luis Vega"],
            "tipo_persona": ["natural_con_negocio", "dependiente"],
            "fuente_ingreso": ["negocio_propio", "empleo_publico"],
            "ciiu_codigo": ["0112", "8411"],
            "rubro_actividad": ["cultivo de arroz", "pesca artesanal"],
            "ubigeo_negocio": ["130101", "130102"],
            "ubigeo_domicilio": ["130101", "130102"],
            "latitud": [-8.1123456789, -8.2],
            "longitud": [-79.01, -79.02],
            "tipo_local": ["propio", "no_aplica"],
            "num_trabajadores": [2, 0],
            "fecha_inicio_actividad": ["2020-12", "2024-12"],
            "fecha_alta_cliente": ["2023-12", "2025-06"],
            "canal_contacto": ["whatsapp", "sms"],
            "agencia_id": ["AG-1301", "AG-1301"],
            "asesor_id": ["AS-1301-01", "AS-1301-01"],
        }
    ).write_parquet(cartera / "clientes.parquet")
    pl.DataFrame(
        {
            "credito_id": ["CR0000001", "CR0000002"],
            "cliente_id": ["CL000001", "CL000001"],
            "tipo_credito": ["microempresa", "consumo_no_revolvente"],
            "monto_desembolsado": [5000.0, 1200.0],
            "fecha_desembolso": ["2025-10", "2025-10"],
            "plazo_meses": [12, 6],
            "tea": [0.35, 0.4],
            "gar_preferida_monto": [1000.0, 0.0],
            "gar_muy_rapida_monto": [0.0, 0.0],
            "gar_autoliquidable_monto": [0.0, 0.0],
            "elegible_planilla": [False, False],
            "pignoraticio": [False, False],
        }
    ).write_parquet(cartera / "creditos.parquet")
    zeros = [0.0, 0.0, 0.0]
    pl.DataFrame(
        {
            "credito_id": ["CR0000001", "CR0000001", "CR0000002"],
            "cliente_id": ["CL000001", "CL000001", "CL000001"],
            "periodo": ["2025-11", "2025-12", "2025-11"],
            "saldo_capital": [4800.0, 4600.0, 1000.0],
            "dias_atraso": [0, 31, 0],
            "cuota_mensual": [450.0, 450.0, 210.0],
            "sk_sin_garantia": [3800.0, 3600.0, 1000.0],
            "sk_gar_preferida": [1000.0, 1000.0, 0.0],
            "sk_gar_muy_rapida": zeros,
            "sk_gar_autoliquidable": zeros,
            "ingreso_mensual": [3000.0, 2500.0, 3000.0],
            "deuda_total_sistema": [6000.0, 7000.0, 6000.0],
            "num_entidades": [2, 3, 2],
            "ratio_cuota_ingreso": [0.2, 0.25, 0.2],
            "nuevos_creditos_mes": [0, 1, 0],
            "fue_reprogramado": [0, 1, 0],
            "categoria": ["Normal", "Deficiente", "Normal"],
            "provision_requerida": [48.0, 1150.0, 10.0],
            "provision_constituida": [48.0, 1150.0, 10.0],
        }
    ).write_parquet(cartera / "snapshot_mensual.parquet")
    dataset = root / "dataset.parquet"
    pl.DataFrame(
        {
            "ubigeo": ["130101", "130101", "130102", "010101"],
            "departamento": ["LA LIBERTAD", "LA LIBERTAD", "LA LIBERTAD", "AMAZONAS"],
            "provincia": ["TRUJILLO", "TRUJILLO", "TRUJILLO", "CHACHAPOYAS"],
            "distrito": ["TRUJILLO", "TRUJILLO", "EL PORVENIR", "CHACHAPOYAS"],
            "periodo": ["2025-11", "2025-12", "2025-12", "2025-12"],
        }
    ).write_parquet(dataset)
    credit = {
        "periodo_hasta": "2026-01",
        "credito_id": "CR0000001",
        "cliente_id": "CL000001",
        "nombre_cliente": "Rosa Quispe",
        "asesor_id": "AS-1301-01",
        "agencia_id": "AG-1301",
        "ubigeo": "130101",
        "departamento": "LA LIBERTAD",
        "provincia": "TRUJILLO",
        "distrito": "TRUJILLO",
        "tipo_credito": "microempresa",
        "rubro_actividad": "cultivo de arroz",
        "saldo_capital": 4600.0,
        "sk_sin_garantia": 3600.0,
        "sk_gar_preferida": 1000.0,
        "sk_gar_muy_rapida": 0.0,
        "sk_gar_autoliquidable": 0.0,
        "dias_atraso_actual": 31,
        "categoria_actual": "Deficiente",
        "tramo_probable": "31-60",
        "afectado": True,
        "provision_constituida": 1150.0,
        "provision_requerida_esperada": 1270.556,
    }
    tramos = ["0", "1-8", "9-30", "31-60", "61-120", "121-365", ">365"]
    pl.DataFrame(
        [
            {
                "meses": meses,
                "data_until": "2025-12",
                **credit,
                "estado_climatico": estado,
                "prob_clima_max": clima,
                "dias_atraso_esperados": dias,
                "categoria_esperada": categoria,
                "prob_deterioro": prob,
                "gasto_provisiones_esperado": gasto,
                **{f"prob_tramo_{t}": (0.4 if t == "0" else 0.1) for t in tramos},
            }
            for meses, estado, clima, dias, categoria, prob, gasto in (
                (1, "medio", 0.3, 3.5, "Normal", 0.012345, -5.0),
                (2, "critico", 0.71234, 12.25, "CPP", 0.2, 120.556),
            )
        ]
    ).write_parquet(forecast / "pronostico_credito.parquet")
    pl.DataFrame(
        {
            "ubigeo": ["130101", "010101"],
            "periodo": ["2026-01", "2026-01"],
            "horizonte": [1, 1],
            "probabilidad": [0.123456, 0.9],
            "estado": ["bajo", "critico"],
        }
    ).write_parquet(forecast / "pronostico_zona_mes.parquet")
    pl.DataFrame(
        {
            "meses": [1, 1],
            "data_until": ["2025-12", "2025-12"],
            "periodo_desde": ["2026-01", "2026-01"],
            "periodo_hasta": ["2026-01", "2026-01"],
            "ubigeo": ["130101", "010101"],
            "departamento": ["LA LIBERTAD", "AMAZONAS"],
            "provincia": ["TRUJILLO", "CHACHAPOYAS"],
            "distrito": ["TRUJILLO", "CHACHAPOYAS"],
            "latitud": [-8.1, -6.2],
            "longitud": [-79.0, -77.8],
            "prob_max": [0.123456, 0.9],
            "prob_alguna": [0.123456, 0.9],
            "mes_pico": ["2026-01", "2026-01"],
            "estado": ["bajo", "critico"],
            "meses_alerta": [0, 1],
            "clientes": [1, 0],
            "creditos": [1, 0],
            "clientes_afectados": [1, 0],
            "saldo_capital": [4600.0, 0.0],
            "provision_constituida": [1150.0, 0.0],
            "provision_requerida_esperada": [1270.556, 0.0],
            "gasto_provisiones_esperado": [120.556, 0.0],
        }
    ).write_parquet(forecast / "pronostico_zona.parquet")
    (forecast / "resumen.json").write_text(
        json.dumps(
            {
                "data_until": "2025-12",
                "generated_at": "2026-12-04T07:06:00+00:00",
                "max_months": 6,
                "windows": [{"meses": 1, "clientes": 1}],
                "files": {},
                "notes": ["Cartera sintética."],
            }
        )
    )
    return cartera, forecast, dataset


def test_parquet_source_builds_the_rows_of_every_table(tmp_path: Path) -> None:
    cartera, forecast, dataset = _write_fixture(tmp_path)
    rows = ParquetCarteraSource(cartera, forecast, dataset).read()

    assert isinstance(rows, CarteraRows)
    assert rows.corte == "2025-12"
    assert list(rows.tablas) == list(load_rules.LOAD_ORDER)
    t = rows.tablas
    # Every district of the climate dataset, once, with its coordinates when known.
    assert sorted(d["ubigeo"] for d in t["distritos"]) == ["010101", "130101", "130102"]
    trujillo = next(d for d in t["distritos"] if d["ubigeo"] == "130101")
    assert trujillo == {
        "ubigeo": "130101",
        "nombre": "TRUJILLO",
        "provincia": "TRUJILLO",
        "departamento": "LA LIBERTAD",
        "latitud": -8.1,
        "longitud": -79.0,
    }
    # Only the catalog rubros the schema lacks are added.
    assert [r["rubro_actividad"] for r in t["catalogo_rubros"]] == ["pesca_artesanal"]
    agencia_id = load_rules.stable_id("agencia", "AG-1301")
    assert t["agencias"] == [
        {
            "agencia_id": agencia_id,
            "agencia_nombre": "Agencia Trujillo (AG-1301)",
            "ubigeo_agencia": "130101",
            "codigo_agencia": "AG-1301",
        }
    ]
    assert t["asesores"] == [
        {
            "asesor_id": load_rules.stable_id("asesor", "AS-1301-01"),
            "agencia_id": agencia_id,
            "nombre": "Ana Ruiz",
            "codigo_asesor": "AS-1301-01",
        }
    ]
    rosa = next(c for c in t["clientes"] if c["codigo_cliente"] == "CL000001")
    assert rosa["cliente_id"] == load_rules.stable_id("cliente", "CL000001")
    assert rosa["tipo_persona"] == "natural_con_negocio"
    assert rosa["rubro_actividad"] == "cultivo_arroz"
    assert rosa["segmento_comercial"] == "microempresa"  # its latest, largest credit
    assert rosa["ubigeo"] == "130101"
    assert rosa["tipo_local"] == "propio"
    assert rosa["latitud"] == -8.112346
    assert (rosa["antiguedad_negocio_meses"], rosa["antiguedad_cliente_meses"]) == (60, 24)
    luis = next(c for c in t["clientes"] if c["codigo_cliente"] == "CL000002")
    assert (luis["tipo_persona"], luis["fuente_ingreso_persona"]) == (
        "natural_dependiente",
        "dependiente_publico",
    )
    assert luis["segmento_comercial"] == "consumo"  # no credits: by person type

    cr1 = next(
        c for c in t["creditos"] if c["credito_id"] == load_rules.stable_id("credito", "CR0000001")
    )
    assert cr1 == {
        "credito_id": load_rules.stable_id("credito", "CR0000001"),
        "cliente_id": rosa["cliente_id"],
        "tipo_credito_sbs": "microempresa",
        "producto": "capital_trabajo",
        "monto_desembolsado": 5000.0,
        "saldo_capital": 4600.0,
        "cuota_mensual": 450.0,
        "tasa_interes_tea": 0.35,
        "plazo_meses": 12,
        "cuotas_pagadas": 2,
        "tipo_garantia_sbs": "preferida",
        "valor_garantia": 1000.0,
        "fecha_desembolso": date(2025, 10, 1),
        "fecha_vencimiento": date(2026, 10, 1),
        "estado_credito": "vencido",
        "es_reprogramado": True,
        "en_periodo_gracia": False,
        "num_reprogramaciones": 1,
    }
    cr2 = next(
        c for c in t["creditos"] if c["credito_id"] == load_rules.stable_id("credito", "CR0000002")
    )
    assert (cr2["estado_credito"], cr2["saldo_capital"]) == ("cancelado", 0.0)

    hist = sorted(
        (h for h in t["historial_pagos_mensual"] if h["credito_id"] == cr1["credito_id"]),
        key=lambda h: h["periodo"],
    )
    assert [(h["periodo"], h["monto_pagado_mes"], h["calificacion_sbs"]) for h in hist] == [
        ("2025-11", 450.0, "normal"),
        ("2025-12", 0.0, "deficiente"),
    ]
    assert hist[1]["provision_estimada"] == 1150.0
    assert hist[1]["saldo_cierre_mes"] == 4600.0
    assert hist[1]["monto_exigible_mes"] == 450.0

    deuda = sorted(t["endeudamiento_externo"], key=lambda d: d["periodo"])
    assert [
        (d["periodo"], d["num_entidades_sf"], d["deuda_total_sf"], d["nuevos_creditos_3m"])
        for d in deuda
    ] == [
        ("2025-11", 2, 6000.0, 0),
        ("2025-12", 3, 7000.0, 1),
    ]

    [evaluacion] = t["evaluaciones_riesgo"]
    assert evaluacion["credito_id"] == cr1["credito_id"]
    assert evaluacion["periodo"] == "2025-12"
    assert (evaluacion["prob_deterioro_30d"], evaluacion["prob_deterioro_60d"]) == (0.0123, 0.2)
    assert evaluacion["nivel_riesgo"] == "rojo"
    assert evaluacion["perdida_esperada"] == 120.56
    assert json.loads(evaluacion["factores"]) == [
        {"factor": "prob_clima_max", "valor": 0.7123},
        {"factor": "dias_atraso_esperados", "valor": 12.25},
        {"factor": "categoria_esperada", "valor": "CPP"},
    ]
    assert evaluacion["modelo_version"] == "provisiones-clima@2025-12"

    clima = sorted(t["clima_distrito_mensual"], key=lambda c: c["ubigeo"])
    assert clima[1] == {
        "ubigeo": "130101",
        "periodo": "2026-01",
        "prob_emergencia_climatica": 0.1235,
        "fuente": "risk_forecast h1 (2025-12)",
    }


def test_parquet_source_copies_the_model_run_as_it_was_stored(tmp_path: Path) -> None:
    cartera, forecast, dataset = _write_fixture(tmp_path)
    t = ParquetCarteraSource(cartera, forecast, dataset).read().tablas

    [corrida] = t["pronostico_provision_corrida"]
    assert corrida == {
        "data_until": "2025-12",
        "generated_at": "2026-12-04T07:06:00+00:00",
        "max_months": 6,
        "ventanas": json.dumps([{"meses": 1, "clientes": 1}]),
        "notas": json.dumps(["Cartera sintética."], ensure_ascii=False),
    }
    creditos = sorted(t["pronostico_provision_credito"], key=lambda c: c["meses"])
    assert [c["meses"] for c in creditos] == [1, 2]
    second = creditos[1]
    assert second["credito_id"] == load_rules.stable_id("credito", "CR0000001")
    assert (second["codigo_credito"], second["codigo_cliente"]) == ("CR0000001", "CL000001")
    assert (second["codigo_asesor"], second["codigo_agencia"]) == ("AS-1301-01", "AG-1301")
    assert second["rubro_actividad"] == "cultivo de arroz"  # as the model saw it
    assert second["gasto_provisiones_esperado"] == 120.556  # not rounded
    assert second["prob_tramos"] == [0.4, 0.1, 0.1, 0.1, 0.1, 0.1, 0.1]
    assert second["afectado"] is True
    assert "cliente_id" not in second and "asesor_id" not in second

    zonas = sorted(t["pronostico_provision_zona"], key=lambda z: z["ubigeo"])
    assert [(z["ubigeo"], z["meses"], z["estado"], z["prob_max"]) for z in zonas] == [
        ("010101", 1, "critico", 0.9),
        ("130101", 1, "bajo", 0.123456),
    ]
    meses = sorted(t["pronostico_provision_zona_mes"], key=lambda z: z["ubigeo"])
    assert meses[1] == {
        "data_until": "2025-12",
        "ubigeo": "130101",
        "periodo": "2026-01",
        "horizonte": 1,
        "probabilidad": 0.123456,
        "estado": "bajo",
    }


def test_parquet_source_rejects_an_unknown_rubro(tmp_path: Path) -> None:
    cartera, forecast, dataset = _write_fixture(tmp_path)
    clientes = pl.read_parquet(cartera / "clientes.parquet").with_columns(
        pl.lit("astronauta").alias("rubro_actividad")
    )
    clientes.write_parquet(cartera / "clientes.parquet")
    with pytest.raises(ValueError, match="astronauta"):
        ParquetCarteraSource(cartera, forecast, dataset).read()


# --- service ---------------------------------------------------------------------------


class _Source:
    def read(self) -> CarteraRows:
        return CarteraRows(corte="2025-12", tablas={"distritos": [{"ubigeo": "130101"}]})


class _Sink:
    def __init__(self) -> None:
        self.calls: list[bool] = []

    async def write(self, rows: CarteraRows, *, commit: bool) -> dict[str, int]:
        self.calls.append(commit)
        return {name: len(r) for name, r in rows.tablas.items()}


@pytest.mark.parametrize("commit", [False, True])
async def test_service_writes_and_reports_whether_it_committed(commit: bool) -> None:
    sink = _Sink()
    summary = await CarteraLoadService(_Source(), sink).load(commit=commit)
    assert sink.calls == [commit]
    assert (summary.corte, summary.filas, summary.confirmado) == (
        "2025-12",
        {"distritos": 1},
        commit,
    )


# --- sql ---------------------------------------------------------------------------------


def test_upsert_keeps_existing_catalogs_and_updates_the_rest() -> None:
    from core.modules.portfolio.infrastructure.persistence.sqlalchemy import upsert_sql

    assert upsert_sql("distritos", ["ubigeo", "nombre"]) == (
        "insert into public.distritos (ubigeo, nombre) values (:ubigeo, :nombre)"
        " on conflict (ubigeo) do nothing"
    )
    assert upsert_sql("historial_pagos_mensual", ["credito_id", "periodo", "dias_atraso"]) == (
        "insert into public.historial_pagos_mensual (credito_id, periodo, dias_atraso)"
        " values (:credito_id, :periodo, :dias_atraso)"
        " on conflict (credito_id, periodo) do update set dias_atraso = excluded.dias_atraso"
    )
    clientes = upsert_sql("clientes", ["cliente_id", "rubro_actividad"])
    assert "sector_economico" in clientes
    assert "where r.rubro_actividad = cast(:rubro_actividad as varchar))" in clientes
    assert clientes.endswith(
        "do update set rubro_actividad = excluded.rubro_actividad,"
        " sector_economico = excluded.sector_economico"
    )
    assert "cast(:factores as jsonb)" in upsert_sql(
        "evaluaciones_riesgo", ["credito_id", "factores"]
    )
