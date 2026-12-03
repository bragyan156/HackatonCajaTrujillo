import time
from collections import defaultdict, deque
from collections.abc import Awaitable, Callable

from fastapi import Request, Response
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.types import ASGIApp

from api.error_handlers import error_response


class RateLimitMiddleware(BaseHTTPMiddleware):
    """Simple in-memory sliding window per client IP. ``limit_per_minute <= 0`` disables it."""

    def __init__(self, app: ASGIApp, limit_per_minute: int) -> None:
        super().__init__(app)
        self._limit = limit_per_minute
        self._hits: defaultdict[str, deque[float]] = defaultdict(deque)

    async def dispatch(
        self, request: Request, call_next: Callable[[Request], Awaitable[Response]]
    ) -> Response:
        if self._limit <= 0 or request.method == "OPTIONS":
            return await call_next(request)
        client = request.client.host if request.client else "unknown"
        now = time.monotonic()
        window = self._hits[client]
        while window and now - window[0] >= 60:
            window.popleft()
        if len(window) >= self._limit:
            return error_response(429, "rate_limited", "Too many requests", {"Retry-After": "60"})
        window.append(now)
        return await call_next(request)
