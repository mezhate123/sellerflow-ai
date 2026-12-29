import json
import logging
from typing import cast

import httpx
from fastapi import FastAPI
from opentelemetry.sdk.trace import ReadableSpan, TracerProvider
from opentelemetry.sdk.trace.export.in_memory_span_exporter import InMemorySpanExporter

from conftest import RecordCollector
from sellerflow.api.middleware import REQUEST_ID_HEADER
from sellerflow.app import create_app
from sellerflow.config import Settings
from sellerflow.observability.context import bind_log_context, get_log_context, reset_log_context
from sellerflow.observability.tracing import configure_tracing


def test_log_context_is_bound_and_restored() -> None:
    assert get_log_context() == {}
    token = bind_log_context(workflow_id="wf-1", tenant_id="tenant-1", connector="shopify")
    assert get_log_context() == {
        "workflow_id": "wf-1",
        "tenant_id": "tenant-1",
        "connector": "shopify",
    }

    reset_log_context(token)

    assert get_log_context() == {}


def test_json_log_contains_only_allowlisted_fields(records: RecordCollector) -> None:
    token = bind_log_context(request_id="req-1", workflow_id="wf-1", job_id="job-1")
    try:
        logging.getLogger("sellerflow.test").info(
            "workflow.step.completed",
            extra={"duration_ms": 12.5, "authorization": "Bearer must-not-leak"},
        )
    finally:
        reset_log_context(token)

    rendered = records.rendered[-1]
    payload = json.loads(rendered)
    assert payload == {
        "timestamp": payload["timestamp"],
        "level": "INFO",
        "logger": "sellerflow.test",
        "event": "workflow.step.completed",
        "trace_id": None,
        "span_id": None,
        "request_id": "req-1",
        "workflow_id": "wf-1",
        "tenant_id": None,
        "job_id": "job-1",
        "connector": None,
        "duration_ms": 12.5,
    }
    assert "must-not-leak" not in rendered


async def test_inbound_w3c_trace_is_propagated_to_server_span_and_logs(
    records: RecordCollector,
) -> None:
    settings = Settings(_env_file=None, environment="test", otel_enabled=False, log_level="DEBUG")  # type: ignore[call-arg]
    app: FastAPI = create_app(settings)
    exporter = InMemorySpanExporter()
    enabled_settings = settings.model_copy(update={"otel_enabled": True})
    provider: TracerProvider | None = configure_tracing(
        app, enabled_settings, span_exporter=exporter
    )
    assert provider is not None
    app.state.tracer_provider = provider
    incoming_trace_id = "4bf92f3577b34da6a3ce929d0e0e4736"
    traceparent = f"00-{incoming_trace_id}-00f067aa0ba902b7-01"

    transport = httpx.ASGITransport(app=app)
    async with (
        app.router.lifespan_context(app),
        httpx.AsyncClient(transport=transport, base_url="http://testserver") as client,
    ):
        response = await client.get("/health/live", headers={"traceparent": traceparent})

    assert response.status_code == 200
    request_index = next(
        index
        for index, record in enumerate(records.records)
        if record.getMessage() == "http.request.completed"
    )
    payload = json.loads(records.rendered[request_index])
    assert payload["trace_id"] == incoming_trace_id
    assert payload["span_id"] is not None
    assert payload["request_id"] == response.headers[REQUEST_ID_HEADER]
    spans = cast(list[ReadableSpan], exporter.get_finished_spans())
    assert any(
        span.context is not None and span.context.trace_id == int(incoming_trace_id, 16)
        for span in spans
    )
