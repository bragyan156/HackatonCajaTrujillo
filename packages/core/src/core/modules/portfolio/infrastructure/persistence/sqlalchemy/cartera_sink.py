"""Upserts the portfolio rows into the CAUCE schema in one transaction.

Never deletes. Districts and catalog rubros that already exist are kept as they are (the
team seeds them with richer data); every other table is updated in place on re-runs, keyed
by the deterministic ids of ``load_rules.stable_id``.
"""

from collections.abc import Sequence
from dataclasses import dataclass

from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncEngine

from core.modules.portfolio.domain.load_rules import LOAD_ORDER, CarteraRows


@dataclass(frozen=True)
class _Upsert:
    conflict: tuple[str, ...]
    update: bool = True
    # Column -> SQL expression, for values the database derives.
    expressions: tuple[tuple[str, str], ...] = ()


_UPSERTS: dict[str, _Upsert] = {
    "distritos": _Upsert(("ubigeo",), update=False),
    "catalogo_rubros": _Upsert(("rubro_actividad",), update=False),
    "agencias": _Upsert(("agencia_id",)),
    "asesores": _Upsert(("asesor_id",)),
    "clientes": _Upsert(
        ("cliente_id",),
        expressions=(
            (
                "sector_economico",
                "(select r.sector_economico from public.catalogo_rubros r"
                " where r.rubro_actividad = cast(:rubro_actividad as varchar))",
            ),
        ),
    ),
    "creditos": _Upsert(("credito_id",)),
    "historial_pagos_mensual": _Upsert(("credito_id", "periodo")),
    "endeudamiento_externo": _Upsert(("cliente_id", "periodo")),
    "evaluaciones_riesgo": _Upsert(
        ("credito_id", "periodo"), expressions=(("factores", "cast(:factores as jsonb)"),)
    ),
    "clima_distrito_mensual": _Upsert(("ubigeo", "periodo")),
    "pronostico_provision_corrida": _Upsert(
        ("data_until",),
        expressions=(
            ("ventanas", "cast(:ventanas as jsonb)"),
            ("notas", "cast(:notas as jsonb)"),
        ),
    ),
    "pronostico_provision_credito": _Upsert(("data_until", "meses", "credito_id")),
    "pronostico_provision_zona": _Upsert(("data_until", "meses", "ubigeo")),
    "pronostico_provision_zona_mes": _Upsert(("data_until", "ubigeo", "periodo")),
}


def upsert_sql(table: str, columns: Sequence[str]) -> str:
    spec = _UPSERTS[table]
    expressions = dict(spec.expressions)
    names = [*columns, *(c for c in expressions if c not in columns)]
    values = [expressions.get(c, f":{c}") for c in names]
    sql = (
        f"insert into public.{table} ({', '.join(names)}) values ({', '.join(values)})"
        f" on conflict ({', '.join(spec.conflict)}) do "
    )
    updates = [f"{c} = excluded.{c}" for c in names if c not in spec.conflict]
    return sql + (f"update set {', '.join(updates)}" if spec.update else "nothing")


class SqlCarteraSink:
    def __init__(self, engine: AsyncEngine, batch_size: int = 2000) -> None:
        self._engine = engine
        self._batch = batch_size

    async def write(self, rows: CarteraRows, *, commit: bool) -> dict[str, int]:
        written: dict[str, int] = {}
        try:
            async with self._engine.connect() as conn:
                transaction = await conn.begin()
                try:
                    for table in LOAD_ORDER:
                        data = rows.tablas.get(table, [])
                        written[table] = len(data)
                        if not data:
                            continue
                        statement = text(upsert_sql(table, list(data[0])))
                        for start in range(0, len(data), self._batch):
                            await conn.execute(statement, data[start : start + self._batch])
                    if commit:
                        await transaction.commit()
                    else:
                        await transaction.rollback()
                except BaseException:
                    await transaction.rollback()
                    raise
        finally:
            await self._engine.dispose()
        return written
