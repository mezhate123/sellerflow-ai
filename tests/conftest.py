"""Shared test fixtures. Tests never read real credentials or call external systems."""

import logging
from collections.abc import AsyncIterator, Iterator

import httpx
import pytest
from fastapi import FastAPI

from sellerflow.app import create_app
from sellerflow.config import Settings
from sellerflow.observability.logging import JsonFormatter


class RecordCollector(logging.Handler):
    """Capture structured records without coupling tests to stdout formatting."""

    def __init__(self) -> None:
        super().__init__(level=logging.DEBUG)
        self.records: list[logging.LogRecord] = []
        self.rendered: list[str] = []

    def emit(self, record: logging.LogRecord) -> None:
        self.records.append(record)
        self.rendered.append(self.format(record))


@pytest.fixture
def settings() -> Settings:
    return Settings(
        _env_file=None,  # type: ignore[call-arg] - pydantic-settings accepts this at runtime
        environment="test",
        otel_enabled=False,
        log_level="DEBUG",
        log_format="json",
    )


@pytest.fixture
def app(settings: Settings) -> FastAPI:
    return create_app(settings)


@pytest.fixture
async def client(app: FastAPI) -> AsyncIterator[httpx.AsyncClient]:
    async with app.router.lifespan_context(app):
        transport = httpx.ASGITransport(app=app)
        async with httpx.AsyncClient(
            transport=transport, base_url="http://testserver"
        ) as test_client:
            yield test_client


@pytest.fixture
def records() -> Iterator[RecordCollector]:
    collector = RecordCollector()
    collector.setFormatter(JsonFormatter())
    logger = logging.getLogger("sellerflow")
    logger.addHandler(collector)
    try:
        yield collector
    finally:
        logger.removeHandler(collector)
