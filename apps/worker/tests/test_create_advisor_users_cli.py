from worker.create_advisor_users import ZoneAdvisor, logins, parse_args, render


def _advisor(code: str, nombre: str) -> ZoneAdvisor:
    return ZoneAdvisor(asesor_id=f"uuid-{code}", codigo_asesor=code, nombre=nombre)


def test_logins_number_the_advisors_by_code_with_simple_credentials() -> None:
    planned = logins([_advisor("AS-1401-01", "Miguel Sánchez"), _advisor("AS-1301-01", "Ana")])
    assert [(p.email, p.password, p.advisor.codigo_asesor) for p in planned] == [
        ("asesor01@cajatrujillo.com", "asesor01", "AS-1301-01"),
        ("asesor02@cajatrujillo.com", "asesor02", "AS-1401-01"),
    ]


def test_defaults_are_a_trial_run() -> None:
    assert parse_args([]).confirmar is False
    assert parse_args(["--confirmar"]).confirmar is True
    assert parse_args(["--", "--confirmar"]).confirmar is True


def test_render_lists_each_login() -> None:
    planned = logins([_advisor("AS-1301-01", "Ana Ruiz")])
    assert render(planned, confirmado=False).splitlines() == [
        "Prueba sin guardar (usa --confirmar para crear los usuarios). Asesores: 1",
        "  asesor01@cajatrujillo.com  asesor01  AS-1301-01  Ana Ruiz",
    ]
    assert render(planned, confirmado=True).startswith("Usuarios de asesores listos. Asesores: 1")
