"""Application composition root: the only place that wires infrastructure to routes."""

import logging
from collections.abc import AsyncGenerator
from contextlib import asynccontextmanager

from fastapi import FastAPI

from sellerflow import __version__
from sellerflow.api.errors import register_exception_handlers
from sellerflow.api.middleware import RequestContextMiddleware
from sellerflow.api.routes.health import router as health_router
from sellerflow.config import Settings, get_settings
from sellerflow.observability.logging import configure_logging
from sellerflow.observability.tracing import configure_tracing, shutdown_tracing

logger = logging.getLogger(__name__)


def create_app(settings: Settings | None = None) -> FastAPI:
    """Build an isolated application instance from explicit or environment settings."""
    resolved = settings or get_settings()
    configure_logging(resolved)

    @asynccontextmanager
    async def lifespan(_app: FastAPI) -> AsyncGenerator[None]:
        logger.info(
            "service.started",
            extra={"service_version": __version__, "environment": resolved.environment},
        )
        try:
            yield
        finally:
            provider = getattr(_app.state, "tracer_provider", None)
            shutdown_tracing(provider)
            logger.info("service.stopped")

    app = FastAPI(
        title="SellerFlow AI",
        summary="CommerceOps AI execution service",
        version=__version__,
        lifespan=lifespan,
        docs_url="/docs",
        redoc_url=None,
        openapi_url="/openapi.json",
    )
    app.state.settings = resolved
    register_exception_handlers(app)
    app.add_middleware(RequestContextMiddleware)
    app.include_router(health_router)

    # Instrumentation must wrap the correlation middleware so its logs observe the server span.
    provider = configure_tracing(app, resolved)
    if provider is not None:
        app.state.tracer_provider = provider
    return app
