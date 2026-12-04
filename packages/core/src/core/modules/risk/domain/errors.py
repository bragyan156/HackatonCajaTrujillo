from core.shared.domain.errors import DomainError, ValidationError


class RiskModelError(DomainError):
    """The risk model answered badly or refused the platform (bad key, error status, bad body)."""

    default_code = "risk_model_failed"


class RiskModelUnavailableError(RiskModelError):
    """The risk model could not be reached in time, or asked us to retry later."""

    default_code = "risk_model_unavailable"


class HazardNotSupportedError(ValidationError):
    """No model covers the requested hazard yet."""

    default_code = "hazard_not_supported"

    def __init__(self, hazard: str) -> None:
        super().__init__(f"The risk model does not cover the hazard {hazard!r} yet")
