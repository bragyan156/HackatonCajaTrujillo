"""Base domain errors. The HTTP layer maps them to status codes in one exception handler."""


class DomainError(Exception):
    """Base class for every expected business failure."""

    default_code = "domain_error"

    def __init__(self, message: str, *, code: str | None = None) -> None:
        super().__init__(message)
        self.message = message
        self.code = code or self.default_code


class NotFoundError(DomainError):
    default_code = "not_found"


class ConflictError(DomainError):
    default_code = "conflict"


class ValidationError(DomainError):
    default_code = "validation_error"


class ForbiddenError(DomainError):
    default_code = "forbidden"


class UnauthorizedError(DomainError):
    default_code = "unauthorized"
