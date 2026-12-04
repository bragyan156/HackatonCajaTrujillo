from core.shared.domain.errors import NotFoundError, ValidationError


class CreditRiskError(Exception):
    """Base error of the credit risk module."""


class PortfolioNotFoundError(CreditRiskError, FileNotFoundError):
    def __init__(self, where: str) -> None:
        super().__init__(
            f"no hay cartera sintética en {where}; genérala con `pnpm portfolio:generate`"
        )


class ArrearsModelNotFoundError(CreditRiskError, FileNotFoundError):
    def __init__(self, where: str) -> None:
        super().__init__(
            f"no hay modelo de atraso en {where}; entrénalo con `pnpm model:train-arrears`"
        )


class InvalidWindowError(CreditRiskError, ValueError):
    def __init__(self, months: int, maximum: int) -> None:
        super().__init__(f"la ventana debe ser de 1 a {maximum} meses (se pidió {months})")


class PortfolioOutOfSyncError(CreditRiskError, ValueError):
    """The portfolio and the climate data do not end in the same month."""

    def __init__(self, portfolio_until: str, climate_until: str) -> None:
        super().__init__(
            f"la cartera llega a {portfolio_until} y el clima a {climate_until}; "
            "vuelve a generar la cartera con los datos de clima actuales"
        )


# --- reading a stored forecast (shown through the API, so they are domain errors) ---------


class ForecastNotFoundError(NotFoundError):
    default_code = "forecast_not_found"

    def __init__(self, where: str) -> None:
        super().__init__(
            f"no hay pronóstico de provisiones en {where}; "
            "ejecútalo con `pnpm model:forecast-provisions`"
        )


class ZoneNotFoundError(NotFoundError):
    default_code = "zone_not_found"

    def __init__(self, ubigeo: str) -> None:
        super().__init__(f"el distrito {ubigeo} no está en el pronóstico")


class ModelReportNotFoundError(NotFoundError):
    default_code = "model_report_not_found"

    def __init__(self, where: str) -> None:
        super().__init__(f"no hay reporte de modelos en {where}; entrena los modelos primero")


class InvalidForecastQueryError(ValidationError):
    default_code = "invalid_forecast_query"
