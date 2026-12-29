"""Public HTTP response contracts."""

from typing import Literal

from pydantic import BaseModel


class HealthResponse(BaseModel):
    """Stable health payload consumed by probes and operators."""

    status: Literal["ok"] = "ok"
    service: str
    version: str


class ErrorDetail(BaseModel):
    code: str
    message: str
    request_id: str | None


class ErrorEnvelope(BaseModel):
    error: ErrorDetail
