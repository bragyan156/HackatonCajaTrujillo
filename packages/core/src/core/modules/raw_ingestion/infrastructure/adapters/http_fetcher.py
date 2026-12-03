"""Downloads public files over HTTP: fixed URLs, Figshare articles and HDX packages."""

import asyncio
import hashlib
import os
import tempfile
from pathlib import Path
from typing import Any

import httpx

from core.modules.raw_ingestion.domain.entities import FetchedFile, FetchKind, RawSourceSpec
from core.modules.raw_ingestion.infrastructure.adapters.filesystem import HEAD_BYTES

USER_AGENT = "raw-data-pipeline/0.1 (+https://www.python-httpx.org)"
_CHUNK = 1024 * 1024


class DownloadError(Exception):
    pass


class HttpxRawFetcher:
    """Streams each file to ``staging_dir``, hashing as it goes, and checks it arrived whole.

    Transient failures (network errors, 5xx, a short body) are retried; 4xx are not, so a
    site that refuses automated clients fails fast instead of being hammered.
    """

    def __init__(
        self,
        staging_dir: Path,
        *,
        transport: httpx.AsyncBaseTransport | None = None,
        attempts: int = 3,
        backoff_seconds: float = 2.0,
        timeout: httpx.Timeout | None = None,
    ) -> None:
        self._staging_dir = staging_dir
        self._transport = transport
        self._attempts = attempts
        self._backoff = backoff_seconds
        self._timeout = timeout or httpx.Timeout(60.0, connect=30.0)

    def _client(self) -> httpx.AsyncClient:
        return httpx.AsyncClient(
            transport=self._transport,
            timeout=self._timeout,
            follow_redirects=True,
            headers={"User-Agent": USER_AGENT},
        )

    async def fetch(self, spec: RawSourceSpec) -> FetchedFile:
        async with self._client() as client:
            url = await self.resolve_url(client, spec)
            last_error: Exception | None = None
            for attempt in range(1, self._attempts + 1):
                try:
                    return await self._download(client, url)
                except (httpx.TransportError, DownloadError) as exc:
                    last_error = exc
                except httpx.HTTPStatusError as exc:
                    if exc.response.status_code < 500:
                        raise DownloadError(f"HTTP {exc.response.status_code} en {url}") from exc
                    last_error = exc
                if attempt < self._attempts:
                    await asyncio.sleep(self._backoff * attempt)
            raise DownloadError(f"{self._attempts} intentos fallidos para {url}: {last_error}")

    async def resolve_url(self, client: httpx.AsyncClient, spec: RawSourceSpec) -> str:
        if spec.kind is FetchKind.DIRECT:
            return spec.url
        if spec.kind is FetchKind.FIGSHARE:
            article = await self._get_json(client, spec.url)
            files = article.get("files") or []
            return _pick(files, spec.file_name, name_key="name", url_key="download_url")
        if spec.kind is FetchKind.HDX:
            package = await self._get_json(client, spec.url)
            resources = (package.get("result") or {}).get("resources") or []
            return _pick(resources, spec.file_name, name_key="name", url_key="url")
        raise DownloadError(f"{spec.key}: {spec.kind.value} sources are not downloaded")

    async def _get_json(self, client: httpx.AsyncClient, url: str) -> dict[str, Any]:
        response = await client.get(url)
        response.raise_for_status()
        data = response.json()
        if not isinstance(data, dict):
            raise DownloadError(f"Respuesta inesperada de {url}")
        return data

    async def _download(self, client: httpx.AsyncClient, url: str) -> FetchedFile:
        staged = _StagedFile(self._staging_dir)
        try:
            async with client.stream("GET", url) as response:
                response.raise_for_status()
                expected = response.headers.get("content-length")
                # content-length is the encoded size; only compare when there was no compression.
                encoding = response.headers.get("content-encoding", "identity")
                async for chunk in response.aiter_bytes(_CHUNK):
                    staged.write(chunk)
            staged.close()
            if expected is not None and encoding == "identity" and int(expected) != staged.size:
                raise DownloadError(f"descarga incompleta de {url}: {staged.size}/{expected} bytes")
        except BaseException:
            staged.remove()
            raise
        return staged.result(url)


class _StagedFile:
    """A ``.part`` file in the staging dir, hashed while it is written."""

    def __init__(self, staging_dir: Path) -> None:
        staging_dir.mkdir(parents=True, exist_ok=True)
        fd, name = tempfile.mkstemp(dir=staging_dir, suffix=".part")
        self.path = Path(name)
        self._out = os.fdopen(fd, "wb")
        self._digest = hashlib.sha256()
        self._head = b""
        self.size = 0

    def write(self, chunk: bytes) -> None:
        self._out.write(chunk)
        self._digest.update(chunk)
        if len(self._head) < HEAD_BYTES:
            self._head += chunk[: HEAD_BYTES - len(self._head)]
        self.size += len(chunk)

    def close(self) -> None:
        self._out.close()

    def remove(self) -> None:
        self._out.close()
        self.path.unlink(missing_ok=True)

    def result(self, url: str) -> FetchedFile:
        return FetchedFile(
            path=str(self.path),
            url=url,
            size_bytes=self.size,
            sha256=self._digest.hexdigest(),
            head=self._head,
        )


def _pick(items: list[Any], file_name: str, *, name_key: str, url_key: str) -> str:
    for item in items:
        if isinstance(item, dict) and item.get(name_key) == file_name and item.get(url_key):
            return str(item[url_key])
    names = [item.get(name_key) for item in items if isinstance(item, dict)]
    raise DownloadError(f"'{file_name}' no esta en la respuesta de la API (hay: {names})")
