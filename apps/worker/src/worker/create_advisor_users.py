"""Give every advisor of the manager's zone a login (DATABASE_URL + Supabase Auth).

    pnpm advisors:create-users                 # trial run: lists the logins, writes nothing
    pnpm advisors:create-users --confirmar     # creates them (also: -- --confirmar)

Advisors of the zone (PORTFOLIO_ZONE_DEPARTMENTS), ordered by code, become
``asesorNN@cajatrujillo.com`` with password ``asesorNN`` (demo data only). Each user gets the
``analyst`` role and is linked to its row (``asesores.user_id``), so the API shows them their
own clients. Re-runnable: an existing user keeps its id and gets the password again.
"""

import argparse
import asyncio
import sys
from collections.abc import Sequence
from dataclasses import dataclass

import httpx
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncConnection, create_async_engine

from core.config import Settings

DOMAIN = "cajatrujillo.com"
ROLE = "analyst"

ZONE_ADVISORS_SQL = """
select s.asesor_id::text as asesor_id, s.codigo_asesor, s.nombre
from public.asesores s
join public.agencias a on a.agencia_id = s.agencia_id
join public.distritos d on d.ubigeo = a.ubigeo_agencia
where s.codigo_asesor is not null and upper(d.departamento) = any(cast(:departamentos as text[]))
order by s.codigo_asesor
"""


@dataclass(frozen=True)
class ZoneAdvisor:
    asesor_id: str
    codigo_asesor: str
    nombre: str


@dataclass(frozen=True)
class Login:
    advisor: ZoneAdvisor
    email: str
    password: str


def logins(advisors: Sequence[ZoneAdvisor]) -> list[Login]:
    """``asesor01``, ``asesor02``... in the order of the advisor codes."""
    ordered = sorted(advisors, key=lambda a: a.codigo_asesor)
    width = max(2, len(str(len(ordered))))
    result = []
    for n, advisor in enumerate(ordered, 1):
        user = f"asesor{n:0{width}d}"
        result.append(Login(advisor=advisor, email=f"{user}@{DOMAIN}", password=user))
    return result


def parse_args(argv: Sequence[str]) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Crea los usuarios de los asesores de la zona")
    parser.add_argument(
        "--confirmar", action="store_true", help="crea los usuarios; sin esta opción solo lista"
    )
    # pnpm 12 forwards the `--` of `pnpm advisors:create-users -- --confirmar` to the script.
    return parser.parse_args(list(argv[1:] if argv[:1] == ["--"] else argv))


def render(planned: Sequence[Login], *, confirmado: bool) -> str:
    title = (
        "Usuarios de asesores listos"
        if confirmado
        else "Prueba sin guardar (usa --confirmar para crear los usuarios)"
    )
    lines = [f"{title}. Asesores: {len(planned)}"]
    lines += [
        f"  {p.email}  {p.password}  {p.advisor.codigo_asesor}  {p.advisor.nombre}" for p in planned
    ]
    return "\n".join(lines)


async def _zone_advisors(conn: AsyncConnection, departamentos: list[str]) -> list[ZoneAdvisor]:
    rows = await conn.execute(text(ZONE_ADVISORS_SQL), {"departamentos": departamentos})
    return [ZoneAdvisor(**dict(r._mapping)) for r in rows]


async def _ensure_user(http: httpx.AsyncClient, conn: AsyncConnection, login: Login) -> str:
    """The auth user id of ``login.email``, created (or given the password again) as needed."""
    found = await conn.execute(
        text("select id::text from auth.users where lower(email) = :email"),
        {"email": login.email},
    )
    user_id = found.scalar()
    metadata = {"nombre": login.advisor.nombre, "codigo_asesor": login.advisor.codigo_asesor}
    if user_id is None:
        response = await http.post(
            "/auth/v1/admin/users",
            json={
                "email": login.email,
                "password": login.password,
                "email_confirm": True,
                "user_metadata": metadata,
            },
        )
    else:
        response = await http.put(
            f"/auth/v1/admin/users/{user_id}",
            json={"password": login.password, "user_metadata": metadata},
        )
    response.raise_for_status()
    return str(response.json()["id"])


async def _link(conn: AsyncConnection, login: Login, user_id: str) -> None:
    await conn.execute(
        text(
            "insert into public.user_roles (user_id, role) values (cast(:user_id as uuid), :role)"
            " on conflict (user_id) do update set role = excluded.role, updated_at = now()"
        ),
        {"user_id": user_id, "role": ROLE},
    )
    # asesores.user_id is unique: free it from any other advisor first.
    await conn.execute(
        text(
            "update public.asesores set user_id = null"
            " where user_id = cast(:user_id as uuid) and asesor_id <> cast(:asesor_id as uuid)"
        ),
        {"user_id": user_id, "asesor_id": login.advisor.asesor_id},
    )
    await conn.execute(
        text(
            "update public.asesores set user_id = cast(:user_id as uuid)"
            " where asesor_id = cast(:asesor_id as uuid)"
        ),
        {"user_id": user_id, "asesor_id": login.advisor.asesor_id},
    )


async def run(settings: Settings, *, confirmar: bool) -> list[Login]:
    departamentos = [
        d.strip().upper() for d in settings.portfolio_zone_departments.split(",") if d.strip()
    ]
    engine = create_async_engine(settings.database_url)
    try:
        async with engine.connect() as conn:
            planned = logins(await _zone_advisors(conn, departamentos))
            if not confirmar:
                return planned
            key = settings.supabase_service_role_key.get_secret_value()
            headers = {"apikey": key, "Authorization": f"Bearer {key}"}
            async with httpx.AsyncClient(
                base_url=settings.supabase_url.rstrip("/"), headers=headers, timeout=30
            ) as http:
                for login in planned:
                    user_id = await _ensure_user(http, conn, login)
                    await _link(conn, login, user_id)
                    await conn.commit()
            return planned
    finally:
        await engine.dispose()


def main(argv: Sequence[str] | None = None) -> int:
    args = parse_args(sys.argv[1:] if argv is None else argv)
    planned = asyncio.run(run(Settings(), confirmar=args.confirmar))
    print(render(planned, confirmado=args.confirmar))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
