"""A value loaded once and refreshed in the background when it gets old (stale-while-refresh).

Only the first ``get`` waits for ``load``; afterwards callers always get the value at hand,
and an old one triggers a single background refresh. A failed refresh keeps the old value.
"""

import logging
import threading
import time
from collections.abc import Callable

logger = logging.getLogger(__name__)

Spawn = Callable[[Callable[[], None]], None]


def spawn_thread(target: Callable[[], None]) -> None:
    threading.Thread(target=target, name="refresh", daemon=True).start()


class RefreshingValue[T]:
    def __init__(
        self,
        load: Callable[[], T],
        ttl_seconds: float,
        clock: Callable[[], float] = time.monotonic,
        spawn: Spawn = spawn_thread,
    ) -> None:
        self._load = load
        self._ttl = ttl_seconds
        self._clock = clock
        self._spawn = spawn
        self._lock = threading.Lock()
        self._value: T | None = None
        self._loaded_at = 0.0
        self._refreshing = False

    def get(self) -> T:
        with self._lock:
            if self._value is None:
                self._value = self._load()
                self._loaded_at = self._clock()
                return self._value
            value = self._value
            if self._clock() - self._loaded_at < self._ttl or self._refreshing:
                return value
            self._refreshing = True
        self._spawn(self._refresh)
        return value

    def _refresh(self) -> None:
        try:
            fresh = self._load()
        except Exception:
            logger.warning("refresh failed; serving the previous value", exc_info=True)
            with self._lock:
                self._refreshing = False
            return
        with self._lock:
            self._value = fresh
            self._loaded_at = self._clock()
            self._refreshing = False
