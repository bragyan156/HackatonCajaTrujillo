from collections.abc import Awaitable, Callable

from fastapi import Request, Response
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.types import ASGIApp

from api.error_handlers import domain_error_response
from core.shared.domain.errors import DomainError, UnauthorizedError

PUBLIC_PATHS = frozenset({"/health", "/openapi.json", "/docs", "/docs/oauth2-redirect", "/redoc"})


class AuthMiddleware(BaseHTTPMiddleware):
    """Bearer token -> ``request.state.principal`` through the core auth service."""

    def __init__(self, app: ASGIApp) -> None:
        super().__init__(app)

    async def dispatch(
        self, request: Request, call_next: Callable[[Request], Awaitable[Response]]
    ) -> Response:
        if request.method == "OPTIONS" or request.url.path in PUBLIC_PATHS:
            return await call_next(request)
        try:
            header = request.headers.get("authorization", "")
            scheme, _, token = header.partition(" ")
            if scheme.lower() != "bearer" or not token.strip():
                raise UnauthorizedError("Missing bearer token")
            container = request.app.state.container
            request.state.principal = await container.auth_service.authenticate(token.strip())
        except DomainError as exc:
            return domain_error_response(exc)
        return await call_next(request)
