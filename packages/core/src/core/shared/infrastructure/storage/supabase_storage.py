from urllib.parse import parse_qs, quote, urlparse

import httpx

from core.shared.application.ports import SignedUpload
from core.shared.domain.errors import ConflictError, NotFoundError
from core.shared.infrastructure.supabase import SupabaseApiConfig


class SupabaseObjectStorage:
    """``ObjectStoragePort`` over the Supabase Storage REST API (private bucket, service role)."""

    def __init__(
        self, config: SupabaseApiConfig, *, transport: httpx.AsyncBaseTransport | None = None
    ) -> None:
        self._config = config
        self._client = httpx.AsyncClient(
            base_url=f"{config.url.rstrip('/')}/storage/v1",
            headers=config.service_headers(),
            timeout=60.0,
            transport=transport,
        )

    def _object(self, path: str) -> str:
        return f"{quote(self._config.bucket)}/{quote(path, safe='/')}"

    async def upload(
        self, path: str, data: bytes, *, content_type: str | None = None, upsert: bool = False
    ) -> None:
        response = await self._client.post(
            f"/object/{self._object(path)}",
            content=data,
            headers={
                "Content-Type": content_type or "application/octet-stream",
                "x-upsert": "true" if upsert else "false",
            },
        )
        if response.status_code == 409 or (
            response.status_code == 400 and "Duplicate" in response.text
        ):
            raise ConflictError(f"Object {path} already exists")
        response.raise_for_status()

    async def download(self, path: str) -> bytes:
        response = await self._client.get(f"/object/authenticated/{self._object(path)}")
        if response.status_code in (400, 404):
            raise NotFoundError(f"Object {path} not found")
        response.raise_for_status()
        return response.content

    async def create_signed_upload_url(self, path: str) -> SignedUpload:
        response = await self._client.post(f"/object/upload/sign/{self._object(path)}")
        response.raise_for_status()
        relative = response.json()["url"]
        token = parse_qs(urlparse(relative).query).get("token", [""])[0]
        signed_url = f"{self._config.public_url.rstrip('/')}/storage/v1{relative}"
        return SignedUpload(path=path, signed_url=signed_url, token=token)

    async def create_signed_download_url(self, path: str, expires_in: int) -> str:
        response = await self._client.post(
            f"/object/sign/{self._object(path)}", json={"expiresIn": expires_in}
        )
        if response.status_code in (400, 404):
            raise NotFoundError(f"Object {path} not found")
        response.raise_for_status()
        relative: str = response.json()["signedURL"]
        return f"{self._config.public_url.rstrip('/')}/storage/v1{relative}"

    async def exists(self, path: str) -> bool:
        response = await self._client.head(f"/object/authenticated/{self._object(path)}")
        if response.status_code == 200:
            return True
        if response.status_code in (400, 404):
            return False
        response.raise_for_status()
        return False

    async def aclose(self) -> None:
        await self._client.aclose()
