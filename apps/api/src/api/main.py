"""App factory: routers, middleware, exception handlers. Importing this module never connects."""

import logging
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import APIRouter, FastAPI
from fastapi.middleware.cors import CORSMiddleware

from api.error_handlers import register_exception_handlers
from api.middleware import AuthMiddleware, RateLimitMiddleware, RequestLoggingMiddleware
from api.modules.cleaning.router import router as cleaning_router
from api.modules.dataset.router import router as dataset_router
from api.modules.evidence.router import router as evidence_router
from api.modules.extraction.router import router as extraction_router
from api.modules.inference.router import router as inference_router
from api.modules.job.router import router as job_router
from api.modules.model_registry.router import router as model_registry_router
from api.modules.risk.router import register_risk_error_handlers
from api.modules.risk.router import router as risk_router
from api.modules.source.router import router as source_router
from api.modules.training.router import router as training_router
from api.modules.user.router import router as user_router
from api.schemas import DataResponse
from core.config import Settings
from core.container import Container, build_container


def create_app(container: Container | None = None) -> FastAPI:
    """Build the FastAPI app.

    With no ``container`` the real one is built on startup (lifespan), so creating the app
    (for example to export the OpenAPI schema) never needs a database or storage.
    """
    settings = container.settings if container is not None else Settings()
    logging.basicConfig(level=settings.log_level)

    @asynccontextmanager
    async def lifespan(app: FastAPI) -> AsyncIterator[None]:
        owned = container is None
        if owned:
            app.state.container = build_container(settings)
        try:
            yield
        finally:
            if owned:
                await app.state.container.aclose()

    app = FastAPI(title="CajaTrujillo API", version="0.1.0", lifespan=lifespan)
    if container is not None:
        app.state.container = container

    # add_middleware wraps: the last one added is the outermost.
    app.add_middleware(AuthMiddleware)
    app.add_middleware(RateLimitMiddleware, limit_per_minute=settings.api_rate_limit_per_minute)
    app.add_middleware(RequestLoggingMiddleware)
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins,
        allow_methods=["*"],
        allow_headers=["*"],
        expose_headers=["X-Request-ID"],
    )
    register_exception_handlers(app)
    register_risk_error_handlers(app)

    @app.get("/health", tags=["health"], operation_id="getHealth")
    async def health() -> DataResponse[dict[str, str]]:
        return DataResponse(data={"status": "ok"})

    v1 = APIRouter(prefix="/api/v1")
    v1.include_router(user_router)
    v1.include_router(dataset_router)
    v1.include_router(job_router)
    for module_router in (
        source_router,
        extraction_router,
        cleaning_router,
        training_router,
        model_registry_router,
        inference_router,
        evidence_router,
        risk_router,
    ):
        v1.include_router(module_router)
    app.include_router(v1)
    return app


app = create_app()
