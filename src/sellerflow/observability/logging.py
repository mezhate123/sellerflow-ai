"""Structured, allowlisted application logging."""

import json
import logging
import sys
import traceback
from datetime import UTC, datetime
from typing import Any

from opentelemetry import trace

from sellerflow.config import Settings
from sellerflow.observability.context import CORRELATION_FIELDS, get_log_context

_HANDLER_NAME_PREFIX = "sellerflow:"
_EXTRA_FIELDS = (
    "http_method",
    "http_route",
    "http_status_code",
    "duration_ms",
    "error_code",
    "service_version",
    "environment",
    "exception_type",
    "exception_stack",
)


def _active_trace_ids() -> tuple[str | None, str | None]:
    span_context = trace.get_current_span().get_span_context()
    if not span_context.is_valid:
        return None, None
    return f"{span_context.trace_id:032x}", f"{span_context.span_id:016x}"


def _record_fields(record: logging.LogRecord) -> dict[str, Any]:
    context = get_log_context()
    trace_id, span_id = _active_trace_ids()
    fields: dict[str, Any] = {
        "timestamp": datetime.fromtimestamp(record.created, tz=UTC)
        .isoformat(timespec="milliseconds")
        .replace("+00:00", "Z"),
        "level": record.levelname,
        "logger": record.name,
        "event": record.getMessage(),
        "trace_id": trace_id,
        "span_id": span_id,
    }
    for key in CORRELATION_FIELDS:
        fields[key] = context.get(key)
    for key in _EXTRA_FIELDS:
        if hasattr(record, key):
            fields[key] = getattr(record, key)
    exception_type = fields.pop("exception_type", None)
    exception_stack = fields.pop("exception_stack", None)
    if isinstance(exception_type, str):
        fields["exception"] = (
            f"{exception_type}\n{exception_stack}"
            if isinstance(exception_stack, str)
            else exception_type
        )
    return fields


def exception_log_fields(exception: BaseException) -> dict[str, str]:
    """Describe an exception by type, file, line, and function without messages or source text."""
    frames = traceback.extract_tb(exception.__traceback__)
    stack = "\n".join(
        f'File "{frame.filename}", line {frame.lineno}, in {frame.name}' for frame in frames
    )
    return {
        "exception_type": f"{type(exception).__module__}.{type(exception).__qualname__}",
        "exception_stack": stack,
    }


def _safe_exception_text(record: logging.LogRecord) -> str | None:
    """Keep diagnostic frames while excluding exception messages that may contain secrets."""
    if not isinstance(record.exc_info, tuple):
        return None
    exception = record.exc_info[1]
    if exception is None:
        return None
    details = exception_log_fields(exception)
    stack = details["exception_stack"]
    exception_type = details["exception_type"]
    return f"{exception_type}\n{stack}" if stack else exception_type


class JsonFormatter(logging.Formatter):
    """Render one JSON object per log record without serializing arbitrary locals."""

    def format(self, record: logging.LogRecord) -> str:
        fields = _record_fields(record)
        exception_text = _safe_exception_text(record)
        if exception_text is not None:
            fields["exception"] = exception_text
        return json.dumps(fields, ensure_ascii=False, separators=(",", ":"))


class ConsoleFormatter(logging.Formatter):
    """Compact human-readable format for local development."""

    def format(self, record: logging.LogRecord) -> str:
        fields = _record_fields(record)
        correlation = " ".join(f"{key}={fields[key]}" for key in ("request_id", "trace_id"))
        message = f"{fields['timestamp']} {fields['level']} {fields['logger']} {fields['event']}"
        rendered = f"{message} {correlation}"
        exception_text = _safe_exception_text(record)
        if exception_text is not None:
            rendered = f"{rendered}\n{exception_text}"
        return rendered


def configure_logging(settings: Settings) -> None:
    """Install one idempotent handler on the application logger namespace."""
    logger = logging.getLogger("sellerflow")
    logger.setLevel(settings.log_level)
    logger.propagate = False
    for existing in list(logger.handlers):
        if (existing.get_name() or "").startswith(_HANDLER_NAME_PREFIX):
            logger.removeHandler(existing)

    handler = logging.StreamHandler(sys.stdout)
    handler.set_name(f"{_HANDLER_NAME_PREFIX}{settings.log_format}")
    handler.setFormatter(JsonFormatter() if settings.log_format == "json" else ConsoleFormatter())
    logger.addHandler(handler)
