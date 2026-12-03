import base64
import json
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


# --- verifier probes (independent verification of the auth adapter) ---
PROBE_SECRET = "s" * 40
PROBE_SUB = "00000000-0000-0000-0000-00000000abcd"


def probe_verifier(secret: str | None = PROBE_SECRET) -> SupabaseJwtVerifier:
    return SupabaseJwtVerifier(
        supabase_url="http://127.0.0.1:1", audience="authenticated", secret=secret
    )


def probe_token(secret: str = PROBE_SECRET, alg: str = "HS256", **over: object) -> str:
    claims: dict[str, object] = {
        "sub": PROBE_SUB,
        "aud": "authenticated",
        "exp": int(time.time()) + 600,
        **over,
    }
    return jwt.encode({k: v for k, v in claims.items() if v is not None}, secret, algorithm=alg)


async def test_probe_valid_token() -> None:
    assert (await probe_verifier().verify(probe_token())).user_id == UUID(PROBE_SUB)


@pytest.mark.parametrize(
    "bad",
    [
        pytest.param(probe_token(secret="x" * 40), id="wrong_secret"),
        pytest.param(probe_token(exp=int(time.time()) - 10), id="expired"),
        pytest.param(probe_token(aud="other"), id="wrong_aud"),
        pytest.param(probe_token(aud=None), id="missing_aud"),
        pytest.param(probe_token(exp=None), id="missing_exp"),
        pytest.param(probe_token(sub=None), id="missing_sub"),
        pytest.param(probe_token(sub="not-a-uuid"), id="non_uuid_sub"),
        pytest.param(probe_token(alg="HS384"), id="hs384_rejected"),
        pytest.param("abc", id="garbage"),
    ],
)
async def test_probe_rejected_tokens(bad: str) -> None:
    with pytest.raises(UnauthorizedError):
        await probe_verifier().verify(bad)


async def test_probe_alg_none_is_rejected() -> None:
    def b64(data: dict[str, object]) -> str:
        return base64.urlsafe_b64encode(json.dumps(data).encode()).rstrip(b"=").decode()

    forged = (
        f"{b64({'alg': 'none', 'typ': 'JWT'})}."
        f"{b64({'sub': PROBE_SUB, 'aud': 'authenticated', 'exp': int(time.time()) + 600})}."
    )
    with pytest.raises(UnauthorizedError):
        await probe_verifier().verify(forged)


async def test_probe_hs256_token_is_rejected_in_jwks_mode() -> None:
    with pytest.raises(UnauthorizedError):
        await probe_verifier(None).verify(probe_token())
