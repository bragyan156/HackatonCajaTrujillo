import json
from collections.abc import Mapping
from typing import Any

from cryptography.fernet import Fernet, InvalidToken

from core.shared.domain.errors import ValidationError


class FernetSecretCipher:
    """``SecretCipherPort`` with Fernet (``CREDENTIALS_ENCRYPTION_KEY``)."""

    def __init__(self, key: str | None) -> None:
        self._fernet = Fernet(key.encode()) if key else None

    def _require(self) -> Fernet:
        if self._fernet is None:
            raise ValidationError(
                "CREDENTIALS_ENCRYPTION_KEY is not configured; cannot store credentials"
            )
        return self._fernet

    def encrypt(self, secret: Mapping[str, Any]) -> str:
        return self._require().encrypt(json.dumps(dict(secret)).encode()).decode()

    def decrypt(self, token: str) -> dict[str, Any]:
        try:
            loaded: dict[str, Any] = json.loads(self._require().decrypt(token.encode()))
        except InvalidToken as exc:
            raise ValidationError(
                "Stored credentials cannot be decrypted with the current key"
            ) from exc
        return loaded
