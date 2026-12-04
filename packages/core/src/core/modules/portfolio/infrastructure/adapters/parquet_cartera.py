"""Reads the synthetic portfolio, the climate dataset and the provision forecast (parquet) and
shapes them as rows of the CAUCE schema, applying ``load_rules``."""

import json
from collections import Counter, defaultdict
from pathlib import Path

import polars as pl

from core.modules.portfolio.domain import load_rules as rules
from core.modules.portfolio.domain.load_rules import CarteraRows

Row = dict[str, object]


def _round(value: float | None, digits: int) -> float | None:
    return None if value is None else round(float(value), digits)


class ParquetCarteraSource:
    """``cartera_dir``: ``clientes``, ``creditos``, ``snapshot_mensual`` and ``asesores``.
    ``forecast_dir``: ``pronostico_credito``, ``pronostico_zona(_mes)`` and ``resumen.json``.
    ``dataset``: the climate dataset, source of the district names."""

    def __init__(self, cartera_dir: Path, forecast_dir: Path, dataset: Path) -> None:
        self._cartera = cartera_dir
        self._forecast = forecast_dir
        self._dataset = dataset

    def read(self) -> CarteraRows:
        clientes = pl.read_parquet(self._cartera / "clientes.parquet")
        creditos = pl.read_parquet(self._cartera / "creditos.parquet")
        snapshot = pl.read_parquet(self._cartera / "snapshot_mensual.parquet").sort(
            "credito_id", "periodo"
        )
        asesores = pl.read_parquet(self._cartera / "asesores.parquet")
        corte = str(snapshot["periodo"].max())
        summary = json.loads((self._forecast / "resumen.json").read_text(encoding="utf-8"))
        data_until = str(summary["data_until"])

        distritos = self._distritos()
        known = {str(d["ubigeo"]) for d in distritos}
        rubros = self._rubros(clientes)
        agencias = self._agencias(clientes, asesores, distritos)
        tablas: dict[str, list[Row]] = {
            "distritos": distritos,
            "catalogo_rubros": rubros,
            "agencias": agencias,
            "asesores": [
                {
                    "asesor_id": rules.stable_id("asesor", r["asesor_id"]),
                    "agencia_id": rules.stable_id("agencia", r["agencia_id"]),
                    "nombre": r["nombre_asesor"],
                    "codigo_asesor": r["asesor_id"],
                }
                for r in asesores.iter_rows(named=True)
            ],
            "clientes": self._clientes(clientes, creditos, corte, known),
            "creditos": self._creditos(creditos, snapshot, corte),
            "historial_pagos_mensual": self._historial(snapshot),
            "endeudamiento_externo": self._endeudamiento(snapshot),
            "evaluaciones_riesgo": self._evaluaciones(data_until),
            "clima_distrito_mensual": self._clima(data_until),
            **self._forecast_run(summary),
        }
        return CarteraRows(corte=corte, tablas={name: tablas[name] for name in rules.LOAD_ORDER})

    def _distritos(self) -> list[Row]:
        names = (
            pl.scan_parquet(self._dataset)
            .select("ubigeo", "distrito", "provincia", "departamento", "periodo")
            .sort("periodo")
            .group_by("ubigeo")
            .last()
            .collect()
        )
        coords = (
            pl.read_parquet(self._forecast / "pronostico_zona.parquet")
            .select("ubigeo", "latitud", "longitud")
            .unique("ubigeo")
        )
        return [
            {
                "ubigeo": r["ubigeo"],
                "nombre": r["distrito"],
                "provincia": r["provincia"],
                "departamento": r["departamento"],
                "latitud": _round(r["latitud"], 6),
                "longitud": _round(r["longitud"], 6),
            }
            for r in names.join(coords, on="ubigeo", how="left")
            .sort("ubigeo")
            .iter_rows(named=True)
        ]

    @staticmethod
    def _rubros(clientes: pl.DataFrame) -> list[Row]:
        used = sorted(clientes["rubro_actividad"].unique().to_list())
        unknown = [r for r in used if r not in rules.RUBROS]
        if unknown:
            raise ValueError(f"rubros sin código en el catálogo: {', '.join(unknown)}")
        rows: list[Row] = []
        for name in used:
            rubro = rules.RUBROS[name]
            if rubro.nuevo:
                lluvia, vias, sequia = rubro.sensibilidad
                rows.append(
                    {
                        "rubro_actividad": rubro.codigo,
                        "sector_economico": rubro.sector,
                        "sensibilidad_lluvia_inund": lluvia,
                        "sensibilidad_bloqueo_vias": vias,
                        "sensibilidad_sequia": sequia,
                    }
                )
        return rows

    @staticmethod
    def _agencias(
        clientes: pl.DataFrame, asesores: pl.DataFrame, distritos: list[Row]
    ) -> list[Row]:
        provincia = {str(d["ubigeo"]): str(d["provincia"]) for d in distritos}
        by_agency: dict[str, Counter[str]] = defaultdict(Counter)
        for r in clientes.select("agencia_id", "ubigeo_negocio").iter_rows(named=True):
            by_agency[r["agencia_id"]][r["ubigeo_negocio"]] += 1
        codes = sorted(set(asesores["agencia_id"].to_list()) | set(by_agency))
        rows: list[Row] = []
        for code in codes:
            counts = by_agency.get(code)
            if counts:
                # Derived: the district where most of its clients do business.
                ubigeo = min(counts, key=lambda u: (-counts[u], u))
            else:
                prefix = code.removeprefix("AG-")
                ubigeo = next((u for u in sorted(provincia) if u.startswith(prefix)), "")
            if ubigeo not in provincia:
                raise ValueError(f"no hay distrito para la agencia {code}")
            rows.append(
                {
                    "agencia_id": rules.stable_id("agencia", code),
                    "agencia_nombre": f"Agencia {provincia[ubigeo].title()} ({code})",
                    "ubigeo_agencia": ubigeo,
                    "codigo_agencia": code,
                }
            )
        return rows

    @staticmethod
    def _clientes(
        clientes: pl.DataFrame, creditos: pl.DataFrame, corte: str, known: set[str]
    ) -> list[Row]:
        # Derived segment: the client's latest credit (the largest when several share a month).
        main_credit = {
            r["cliente_id"]: r["tipo_credito"]
            for r in creditos.sort(["fecha_desembolso", "monto_desembolsado"])
            .group_by("cliente_id")
            .last()
            .iter_rows(named=True)
        }
        rows: list[Row] = []
        for r in clientes.iter_rows(named=True):
            if r["ubigeo_negocio"] not in known:
                raise ValueError(f"distrito {r['ubigeo_negocio']} desconocido ({r['cliente_id']})")
            tipo_persona = rules.TIPO_PERSONA[r["tipo_persona"]]
            rows.append(
                {
                    "cliente_id": rules.stable_id("cliente", r["cliente_id"]),
                    "codigo_cliente": r["cliente_id"],
                    "nombre": r["nombre_cliente"],
                    "tipo_persona": tipo_persona,
                    "fuente_ingreso_persona": rules.FUENTE_INGRESO[r["fuente_ingreso"]],
                    "ciiu_codigo": r["ciiu_codigo"],
                    "rubro_actividad": rules.RUBROS[r["rubro_actividad"]].codigo,
                    "segmento_comercial": rules.segmento(
                        main_credit.get(r["cliente_id"]), tipo_persona
                    ),
                    "ubigeo": r["ubigeo_negocio"],
                    "tipo_local": r["tipo_local"],
                    "latitud": _round(r["latitud"], 6),
                    "longitud": _round(r["longitud"], 6),
                    "antiguedad_negocio_meses": rules.meses_entre(
                        r["fecha_inicio_actividad"], corte
                    ),
                    "antiguedad_cliente_meses": rules.meses_entre(r["fecha_alta_cliente"], corte),
                    "canal_contacto": r["canal_contacto"],
                    "agencia_id": rules.stable_id("agencia", r["agencia_id"]),
                    "asesor_id": rules.stable_id("asesor", r["asesor_id"]),
                }
            )
        return rows

    @staticmethod
    def _creditos(creditos: pl.DataFrame, snapshot: pl.DataFrame, corte: str) -> list[Row]:
        reprog = snapshot.with_columns(
            (
                (pl.col("fue_reprogramado") == 1)
                & (pl.col("fue_reprogramado").shift(1).over("credito_id").fill_null(0) == 0)
            ).alias("nueva_reprogramacion")
        )
        history = (
            reprog.group_by("credito_id")
            .agg(
                pl.col("periodo").last().alias("ultimo_periodo"),
                pl.col("saldo_capital").last(),
                pl.col("cuota_mensual").last(),
                pl.col("dias_atraso").last(),
                pl.col("fue_reprogramado").last().alias("reprogramado_ultimo"),
                pl.col("fue_reprogramado").max().alias("reprogramado_alguna"),
                pl.col("nueva_reprogramacion").sum().alias("num_reprogramaciones"),
            )
            .rows_by_key("credito_id", named=True, unique=True)
        )
        rows: list[Row] = []
        for r in creditos.iter_rows(named=True):
            h = history[r["credito_id"]]
            estado = rules.estado_credito(h["ultimo_periodo"], corte, h["dias_atraso"])
            tipo_garantia, valor_garantia = rules.garantia(
                r["gar_preferida_monto"], r["gar_muy_rapida_monto"], r["gar_autoliquidable_monto"]
            )
            rows.append(
                {
                    "credito_id": rules.stable_id("credito", r["credito_id"]),
                    "cliente_id": rules.stable_id("cliente", r["cliente_id"]),
                    "tipo_credito_sbs": r["tipo_credito"],
                    "producto": rules.producto(r["tipo_credito"]),
                    "monto_desembolsado": round(r["monto_desembolsado"], 2),
                    "saldo_capital": 0.0 if estado == "cancelado" else round(h["saldo_capital"], 2),
                    "cuota_mensual": round(h["cuota_mensual"], 2),
                    "tasa_interes_tea": round(r["tea"], 4),
                    "plazo_meses": r["plazo_meses"],
                    "cuotas_pagadas": min(
                        r["plazo_meses"],
                        rules.meses_entre(r["fecha_desembolso"], h["ultimo_periodo"]),
                    ),
                    "tipo_garantia_sbs": tipo_garantia,
                    "valor_garantia": valor_garantia,
                    "fecha_desembolso": rules.primer_dia(r["fecha_desembolso"]),
                    "fecha_vencimiento": rules.sumar_meses(r["fecha_desembolso"], r["plazo_meses"]),
                    "estado_credito": estado,
                    "es_reprogramado": bool(h["reprogramado_alguna"]),
                    "en_periodo_gracia": bool(h["reprogramado_ultimo"]) and estado == "vigente",
                    "num_reprogramaciones": int(h["num_reprogramaciones"]),
                }
            )
        return rows

    @staticmethod
    def _historial(snapshot: pl.DataFrame) -> list[Row]:
        frame = snapshot.with_columns(
            pl.col("dias_atraso").shift(1).over("credito_id").fill_null(0).alias("dias_previos")
        )
        return [
            {
                "credito_id": rules.stable_id("credito", r["credito_id"]),
                "periodo": r["periodo"],
                "saldo_cierre_mes": round(r["saldo_capital"], 2),
                "monto_exigible_mes": round(r["cuota_mensual"], 2),
                "monto_pagado_mes": rules.monto_pagado(
                    r["cuota_mensual"], r["dias_atraso"], r["dias_previos"]
                ),
                "dias_atraso": r["dias_atraso"],
                "ventas_mensuales_est": round(max(r["ingreso_mensual"], 0.0), 2),
                "calificacion_sbs": rules.CALIFICACION_SBS[r["categoria"]],
                "provision_estimada": round(r["provision_requerida"], 2),
            }
            for r in frame.iter_rows(named=True)
        ]

    @staticmethod
    def _endeudamiento(snapshot: pl.DataFrame) -> list[Row]:
        frame = (
            snapshot.group_by("cliente_id", "periodo")
            .agg(
                pl.col("num_entidades").max(),
                pl.col("deuda_total_sistema").max(),
                pl.col("nuevos_creditos_mes").max(),
            )
            .sort("cliente_id", "periodo")
            .with_columns(
                pl.col("nuevos_creditos_mes")
                .rolling_sum(window_size=3, min_samples=1)
                .over("cliente_id")
                .alias("nuevos_3m")
            )
        )
        return [
            {
                "cliente_id": rules.stable_id("cliente", r["cliente_id"]),
                "periodo": r["periodo"],
                "num_entidades_sf": r["num_entidades"],
                "deuda_total_sf": round(r["deuda_total_sistema"], 2),
                "deuda_vencida_sf": 0.0,
                "nuevos_creditos_3m": int(r["nuevos_3m"]),
            }
            for r in frame.iter_rows(named=True)
        ]

    def _evaluaciones(self, data_until: str) -> list[Row]:
        forecast = pl.read_parquet(self._forecast / "pronostico_credito.parquet")
        prob_30 = {
            r["credito_id"]: r["prob_deterioro"]
            for r in forecast.filter(pl.col("meses") == 1).iter_rows(named=True)
        }
        rows: list[Row] = []
        for r in forecast.filter(pl.col("meses") == 2).iter_rows(named=True):
            factores = [
                {"factor": "prob_clima_max", "valor": round(r["prob_clima_max"], 4)},
                {"factor": "dias_atraso_esperados", "valor": round(r["dias_atraso_esperados"], 4)},
                {"factor": "categoria_esperada", "valor": r["categoria_esperada"]},
            ]
            rows.append(
                {
                    "credito_id": rules.stable_id("credito", r["credito_id"]),
                    "periodo": data_until,
                    "prob_deterioro_60d": round(r["prob_deterioro"], 4),
                    "prob_deterioro_30d": _round(prob_30.get(r["credito_id"]), 4),
                    "nivel_riesgo": rules.NIVEL_RIESGO[r["estado_climatico"]],
                    "perdida_esperada": round(max(r["gasto_provisiones_esperado"], 0.0), 2),
                    "factores": json.dumps(factores, ensure_ascii=False),
                    "modelo_version": f"provisiones-clima@{data_until}",
                }
            )
        return rows

    def _clima(self, data_until: str) -> list[Row]:
        frame = (
            pl.read_parquet(self._forecast / "pronostico_zona_mes.parquet")
            .sort("horizonte")
            .unique(["ubigeo", "periodo"], keep="first")
            .sort("ubigeo", "periodo")
        )
        return [
            {
                "ubigeo": r["ubigeo"],
                "periodo": r["periodo"],
                "prob_emergencia_climatica": round(r["probabilidad"], 4),
                "fuente": f"risk_forecast h{r['horizonte']} ({data_until})",
            }
            for r in frame.iter_rows(named=True)
        ]

    def _forecast_run(self, summary: dict[str, object]) -> dict[str, list[Row]]:
        """The model run exactly as the worker stored it (no rounding), keyed by its month."""
        data_until = str(summary["data_until"])
        credits = pl.read_parquet(self._forecast / "pronostico_credito.parquet")
        tramos = [c for c in credits.columns if c.startswith("prob_tramo_")]
        renamed = {
            "credito_id": "codigo_credito",
            "cliente_id": "codigo_cliente",
            "asesor_id": "codigo_asesor",
            "agencia_id": "codigo_agencia",
        }
        credit_rows: list[Row] = []
        for r in credits.iter_rows(named=True):
            row: Row = {renamed.get(k, k): v for k, v in r.items() if k not in tramos}
            row["credito_id"] = rules.stable_id("credito", r["credito_id"])
            row["prob_tramos"] = [float(r[c]) for c in tramos]
            credit_rows.append(row)
        zones = pl.read_parquet(self._forecast / "pronostico_zona.parquet")
        months = pl.read_parquet(self._forecast / "pronostico_zona_mes.parquet")
        return {
            "pronostico_provision_corrida": [
                {
                    "data_until": data_until,
                    "generated_at": str(summary["generated_at"]),
                    "max_months": int(str(summary["max_months"])),
                    "ventanas": json.dumps(summary["windows"], ensure_ascii=False),
                    "notas": json.dumps(summary.get("notes", []), ensure_ascii=False),
                }
            ],
            "pronostico_provision_credito": credit_rows,
            "pronostico_provision_zona": list(zones.iter_rows(named=True)),
            "pronostico_provision_zona_mes": [
                {"data_until": data_until, **r} for r in months.iter_rows(named=True)
            ],
        }
