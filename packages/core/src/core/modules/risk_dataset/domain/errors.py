from core.shared.domain.errors import NotFoundError, ValidationError


class MissingRawInputError(NotFoundError):
    def __init__(self, keys: list[str]) -> None:
        super().__init__(
            f"Faltan datos crudos: {', '.join(keys)}. Corre primero la ingesta (pnpm raw:ingest)."
        )


class UnexpectedRawLayoutError(ValidationError):
    """A raw file no longer has the layout the builder reads (columns moved or renamed)."""

    default_code = "unexpected_raw_layout"
