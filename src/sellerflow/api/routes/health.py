"""Liveness and readiness probes."""

from typing import cast

from fastapi import APIRouter, Request, status

from sellerflow import __version__
from sellerflow.api.schemas import HealthResponse
from sellerflow.config import Settings

router = APIRouter(prefix="/health", tags=["health"])


def _settings(request: Request) -> Settings:
    return cast(Settings, request.app.state.settings)


@router.get(
    "/live",
    response_model=HealthResponse,
    status_code=status.HTTP_200_OK,
    summary="Report whether the HTTP process is alive",
)
async def liveness(request: Request) -> HealthResponse:
    settings = _settings(request)
    return HealthResponse(service=settings.service_name, version=__version__)


@router.get(
    "/ready",
    response_model=HealthResponse,
    status_code=status.HTTP_200_OK,
    summary="Report whether the service can accept traffic",
)
async def readiness(request: Request) -> HealthResponse:
    # M0 owns no external dependencies. Readiness checks arrive with PostgreSQL and Redis.
    settings = _settings(request)
    return HealthResponse(service=settings.service_name, version=__version__)
