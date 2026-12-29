"""Map framework and unexpected failures onto one public error contract."""

import logging

from fastapi import FastAPI, Request, status
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException as StarletteHTTPException

from sellerflow.api.schemas import ErrorDetail, ErrorEnvelope
from sellerflow.observability.context import get_log_context
from sellerflow.observability.logging import exception_log_fields

logger = logging.getLogger(__name__)


def _error_response(
    *,
    status_code: int,
    code: str,
    message: str,
    headers: dict[str, str] | None = None,
) -> JSONResponse:
    envelope = ErrorEnvelope(
        error=ErrorDetail(
            code=code, message=message, request_id=get_log_context().get("request_id")
        )
    )
    return JSONResponse(
        status_code=status_code,
        content=envelope.model_dump(mode="json"),
        headers=headers,
    )


def _code_for_status(status_code: int) -> str:
    return {
        status.HTTP_404_NOT_FOUND: "NOT_FOUND",
        status.HTTP_405_METHOD_NOT_ALLOWED: "METHOD_NOT_ALLOWED",
    }.get(status_code, "HTTP_ERROR")


def internal_error_response() -> JSONResponse:
    """Return the public 500 contract without exposing an exception or its message."""
    return _error_response(
        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        code="INTERNAL_ERROR",
        message="An internal error occurred",
    )


async def handle_validation_error(_request: Request, exc: RequestValidationError) -> JSONResponse:
    logger.info(
        "http.request.validation_failed",
        extra={"error_code": "VALIDATION_ERROR", "validation_error_count": len(exc.errors())},
    )
    return _error_response(
        status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
        code="VALIDATION_ERROR",
        message="Request validation failed",
    )


async def handle_http_exception(_request: Request, exc: StarletteHTTPException) -> JSONResponse:
    code = _code_for_status(exc.status_code)
    message = exc.detail
    headers = dict(exc.headers) if exc.headers else None
    return _error_response(status_code=exc.status_code, code=code, message=message, headers=headers)


async def handle_unexpected_error(_request: Request, exc: Exception) -> JSONResponse:
    logger.error(
        "http.request.unhandled_error",
        extra={"error_code": "INTERNAL_ERROR", **exception_log_fields(exc)},
    )
    return internal_error_response()


def register_exception_handlers(app: FastAPI) -> None:
    app.add_exception_handler(RequestValidationError, handle_validation_error)  # type: ignore[arg-type]
    app.add_exception_handler(StarletteHTTPException, handle_http_exception)  # type: ignore[arg-type]
    app.add_exception_handler(Exception, handle_unexpected_error)
