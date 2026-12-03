import time
from uuid import UUID

import jwt
import pytest

from core.modules.auth.infrastructure.adapters import SupabaseJwtVerifier
from core.shared.domain.errors import UnauthorizedError

SECRET = "a-test-secret-that-is-long-enough-for-hs256"
USER = UUID(int=42)


def token(**overrides: object) -> str:
    claims = {
        "sub": str(USER),
        "email": "a@example.com",
        "aud": "authenticated",
        "exp": int(time.time()) + 60,
        **overrides,
    }
    return jwt.encode(claims, SECRET, algorithm="HS256")


def verifier() -> SupabaseJwtVerifier:
    return SupabaseJwtVerifier(
        supabase_url="http://127.0.0.1:54321", audience="authenticated", secret=SECRET
    )


async def test_valid_hs256_token_yields_claims() -> None:
    claims = await verifier().verify(token())
    assert claims.user_id == USER and claims.email == "a@example.com"


@pytest.mark.parametrize(
    "bad",
    [token(exp=1), token(aud="other"), "garbage", jwt.encode({"sub": "x"}, "w" * 40, "HS256")],
)
async def test_invalid_tokens_are_unauthorized(bad: str) -> None:
    with pytest.raises(UnauthorizedError):
        await verifier().verify(bad)
