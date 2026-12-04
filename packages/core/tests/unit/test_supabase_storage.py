import httpx
import pytest

from core.shared.domain.errors import NotFoundError
from core.shared.infrastructure.storage import SupabaseObjectStorage
from core.shared.infrastructure.supabase import SupabaseApiConfig

CONFIG = SupabaseApiConfig(
    url="http://sb.internal",
    public_url="http://sb.public",
    service_role_key="svc",
    bucket="datasets",
)


def storage(handler: httpx.MockTransport) -> SupabaseObjectStorage:
    return SupabaseObjectStorage(CONFIG, transport=handler)


async def test_signed_upload_url_is_built_on_the_public_url_with_token() -> None:
    def handle(request: httpx.Request) -> httpx.Response:
        assert request.url.path == "/storage/v1/object/upload/sign/datasets/raw/a/b.csv"
        assert request.headers["authorization"] == "Bearer svc"
        return httpx.Response(
            200, json={"url": "/object/upload/sign/datasets/raw/a/b.csv?token=abc"}
        )

    signed = await storage(httpx.MockTransport(handle)).create_signed_upload_url("raw/a/b.csv")
    assert signed.signed_url == (
        "http://sb.public/storage/v1/object/upload/sign/datasets/raw/a/b.csv?token=abc"
    )
    assert signed.token == "abc" and signed.path == "raw/a/b.csv"


async def test_upload_download_and_exists() -> None:
    store: dict[str, bytes] = {}

    def handle(request: httpx.Request) -> httpx.Response:
        key = request.url.path.split("/datasets/", 1)[1]
        if request.method == "POST":
            store[key] = request.content
            return httpx.Response(200, json={"Key": key})
        if key not in store:
            return httpx.Response(400, json={"error": "not_found"})
        return httpx.Response(200, content=store[key])

    adapter = storage(httpx.MockTransport(handle))
    await adapter.upload("raw/x.parquet", b"data", content_type="application/octet-stream")
    assert await adapter.exists("raw/x.parquet")
    assert await adapter.download("raw/x.parquet") == b"data"
    assert not await adapter.exists("raw/missing")
    with pytest.raises(NotFoundError):
        await adapter.download("raw/missing")


async def test_signed_download_url_is_built_on_the_public_url_and_expires() -> None:
    def handle(request: httpx.Request) -> httpx.Response:
        assert request.method == "POST"
        assert request.url.path == "/storage/v1/object/sign/datasets/evidence/uploads/a.jpg"
        assert request.headers["authorization"] == "Bearer svc"
        assert request.read() == b'{"expiresIn":600}'
        return httpx.Response(
            200, json={"signedURL": "/object/sign/datasets/evidence/uploads/a.jpg?token=xyz"}
        )

    url = await storage(httpx.MockTransport(handle)).create_signed_download_url(
        "evidence/uploads/a.jpg", 600
    )
    assert (
        url == "http://sb.public/storage/v1/object/sign/datasets/evidence/uploads/a.jpg?token=xyz"
    )


async def test_signed_download_url_of_a_missing_object_is_not_found() -> None:
    def handle(request: httpx.Request) -> httpx.Response:
        return httpx.Response(400, json={"error": "not_found"})

    with pytest.raises(NotFoundError):
        await storage(httpx.MockTransport(handle)).create_signed_download_url("evidence/x.jpg", 60)
