from uuid import UUID

from core.shared.application.ports import ObjectStoragePort


class BucketModelArtifactStorage:
    """``ModelArtifactStoragePort`` storing ``models/{id}/{version}/model.joblib``."""

    def __init__(self, storage: ObjectStoragePort) -> None:
        self._storage = storage

    async def save(self, model_id: UUID, version: int, artifact: bytes) -> str:
        path = f"models/{model_id}/{version}/model.joblib"
        await self._storage.upload(
            path, artifact, content_type="application/octet-stream", upsert=True
        )
        return path

    async def load(self, path: str) -> bytes:
        return await self._storage.download(path)
