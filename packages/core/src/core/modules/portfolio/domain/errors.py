from core.shared.domain.errors import NotFoundError, ValidationError


class PortfolioDataNotFoundError(NotFoundError):
    default_code = "portfolio_not_found"

    def __init__(self, where: str) -> None:
        super().__init__(
            f"no hay cartera sintética o pronóstico en {where}; genera la cartera y ejecuta "
            "`pnpm model:forecast-provisions`"
        )


class AdvisorNotFoundError(NotFoundError):
    default_code = "advisor_not_found"

    def __init__(self, asesor_id: str) -> None:
        super().__init__(f"el asesor de demostración {asesor_id} no está en la cartera")


class InvalidMonitorWindowError(ValidationError):
    default_code = "invalid_monitor_window"

    def __init__(self, months: int, maximum: int) -> None:
        super().__init__(f"la ventana debe ser de 1 a {maximum} meses (se pidió {months})")
