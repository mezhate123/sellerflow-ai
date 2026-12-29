"""OpenTelemetry SDK setup and request instrumentation."""

from fastapi import FastAPI
from opentelemetry import trace
from opentelemetry.exporter.otlp.proto.http.trace_exporter import OTLPSpanExporter
from opentelemetry.instrumentation.fastapi import FastAPIInstrumentor
from opentelemetry.sdk.resources import (
    DEPLOYMENT_ENVIRONMENT,
    SERVICE_NAME,
    SERVICE_VERSION,
    Resource,
)
from opentelemetry.sdk.trace import TracerProvider
from opentelemetry.sdk.trace.export import BatchSpanProcessor, SimpleSpanProcessor, SpanExporter

from sellerflow import __version__
from sellerflow.config import Settings


def configure_tracing(
    app: FastAPI,
    settings: Settings,
    *,
    span_exporter: SpanExporter | None = None,
) -> TracerProvider | None:
    """Configure OTLP/HTTP tracing and instrument inbound HTTP handling.

    The exporter hook is an explicit seam for deterministic tests; production uses the OTLP
    exporter configured by settings.
    """
    if not settings.otel_enabled:
        return None

    resource = Resource.create(
        {
            SERVICE_NAME: settings.service_name,
            SERVICE_VERSION: __version__,
            DEPLOYMENT_ENVIRONMENT: settings.environment,
        }
    )
    provider = TracerProvider(resource=resource)
    exporter = span_exporter or OTLPSpanExporter(endpoint=str(settings.otel_exporter_otlp_endpoint))
    processor = (
        SimpleSpanProcessor(exporter) if span_exporter is not None else BatchSpanProcessor(exporter)
    )
    provider.add_span_processor(processor)
    trace.set_tracer_provider(provider)
    FastAPIInstrumentor.instrument_app(app, tracer_provider=provider)
    return provider


def shutdown_tracing(provider: TracerProvider | None) -> None:
    """Flush pending spans and stop exporter threads during application shutdown."""
    if provider is None:
        return
    provider.force_flush(timeout_millis=5_000)
    provider.shutdown()
