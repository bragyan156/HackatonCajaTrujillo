from dataclasses import dataclass
from typing import Protocol


@dataclass(frozen=True, slots=True)
class SignedUpload:
    """A pre-authorized upload target the browser can PUT a file to."""

    path: str
    signed_url: str
    token: str


class ObjectStoragePort(Protocol):
    async def upload(
        self, path: str, data: bytes, *, content_type: str | None = None, upsert: bool = False
    ) -> None: ...

    async def download(self, path: str) -> bytes: ...

    async def create_signed_upload_url(self, path: str) -> SignedUpload: ...

    async def create_signed_download_url(self, path: str, expires_in: int) -> str:
        """A time-limited URL (``expires_in`` seconds) the browser can GET the object from."""
        ...

    async def exists(self, path: str) -> bool: ...
