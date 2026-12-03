import asyncio
from typing import Any
from uuid import UUID

import jwt
from jwt import PyJWKClient
from jwt.types import Options

from core.modules.auth.domain.entities import TokenClaims
from core.shared.domain.errors import UnauthorizedError

_JWKS_ALGORITHMS = ["RS256", "ES256"]
_REQUIRED: Options = {"require": ["exp", "sub", "aud"]}


class SupabaseJwtVerifier:
    """Verifies Supabase Auth access tokens.

    HS256 with the shared secret when ``secret`` is set, otherwise asymmetric keys from the
    project's JWKS endpoint (``<SUPABASE_URL>/auth/v1/.well-known/jwks.json``).
    """

    def __init__(self, *, supabase_url: str, audience: str, secret: str | None = None) -> None:
        self._secret = secret or None
        self._audience = audience
        self._jwks = PyJWKClient(
            f"{supabase_url.rstrip('/')}/auth/v1/.well-known/jwks.json", cache_keys=True
        )

    async def verify(self, token: str) -> TokenClaims:
        try:
            payload = await asyncio.to_thread(self._decode, token)
            return TokenClaims(user_id=UUID(str(payload["sub"])), email=payload.get("email"))
        except (jwt.PyJWTError, KeyError, ValueError) as exc:
            raise UnauthorizedError("Invalid or expired access token") from exc

    def _decode(self, token: str) -> dict[str, Any]:
        if self._secret:
            return jwt.decode(
                token,
                self._secret,
                algorithms=["HS256"],
                audience=self._audience,
                options=_REQUIRED,
            )
        key = self._jwks.get_signing_key_from_jwt(token).key
        return jwt.decode(
            token,
            key,
            algorithms=_JWKS_ALGORITHMS,
            audience=self._audience,
            options=_REQUIRED,
        )
