from collections import OrderedDict
from collections.abc import Awaitable, Callable
from typing import Any
from uuid import UUID


class LoadedModelCache:
    """Small LRU of loaded models keyed by ``(model_id, version)``.

    A promotion changes which version is production, so the next lookup uses a different key
    and the new model is loaded; superseded entries age out (or ``evict_model`` drops them).
    """

    def __init__(self, max_entries: int = 8) -> None:
        self._max = max_entries
        self._items: OrderedDict[tuple[UUID, int], Any] = OrderedDict()
        self.loads = 0

    async def get_or_load(
        self, model_id: UUID, version: int, loader: Callable[[], Awaitable[Any]]
    ) -> Any:
        key = (model_id, version)
        if key in self._items:
            self._items.move_to_end(key)
            return self._items[key]
        model = await loader()
        self.loads += 1
        self._items[key] = model
        while len(self._items) > self._max:
            self._items.popitem(last=False)
        return model

    def evict_model(self, model_id: UUID) -> None:
        for key in [k for k in self._items if k[0] == model_id]:
            del self._items[key]
