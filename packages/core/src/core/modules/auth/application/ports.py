from typing import Protocol

from core.modules.auth.domain.entities import TokenClaims


class TokenVerifierPort(Protocol):
    async def verify(self, token: str) -> TokenClaims:
        """Return the claims of a valid token, or raise ``UnauthorizedError``."""
        ...
