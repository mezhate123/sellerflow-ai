"""Async-safe correlation fields attached to log records."""

from collections.abc import Mapping
from contextvars import ContextVar, Token
from types import MappingProxyType

CORRELATION_FIELDS = ("request_id", "workflow_id", "tenant_id", "job_id", "connector")

_context: ContextVar[dict[str, str] | None] = ContextVar("sellerflow_log_context", default=None)


def bind_log_context(
    *,
    request_id: str | None = None,
    workflow_id: str | None = None,
    tenant_id: str | None = None,
    job_id: str | None = None,
    connector: str | None = None,
) -> Token[dict[str, str] | None]:
    """Bind allowlisted correlation fields and return a token for deterministic cleanup."""
    updated = (_context.get() or {}).copy()
    values = {
        "request_id": request_id,
        "workflow_id": workflow_id,
        "tenant_id": tenant_id,
        "job_id": job_id,
        "connector": connector,
    }
    for key, value in values.items():
        if value is not None:
            updated[key] = value
    return _context.set(updated)


def reset_log_context(token: Token[dict[str, str] | None]) -> None:
    """Restore the context that existed before the matching bind call."""
    _context.reset(token)


def get_log_context() -> Mapping[str, str]:
    """Expose a read-only snapshot of the current task's correlation fields."""
    return MappingProxyType(_context.get() or {})
