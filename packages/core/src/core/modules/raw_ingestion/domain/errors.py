from core.shared.domain.errors import NotFoundError, ValidationError


class RawFileInvalidError(ValidationError):
    default_code = "raw_file_invalid"


class UnknownRawSourceError(NotFoundError):
    def __init__(self, keys: list[str]) -> None:
        super().__init__(f"Unknown raw source(s): {', '.join(keys)}")
