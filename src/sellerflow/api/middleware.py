"""Pure ASGI middleware that correlates each request without logging request content."""

import logging
import re
from time import perf_counter
from uuid import uuid4

from starlette.datastructures import Headers
from starlette.types import ASGIApp, Message, Receive, Scope, Send

from sellerflow.api.errors import internal_error_response
from sellerflow.observability.context import bind_log_context, reset_log_context
from sellerflow.observability.logging import exception_log_fields

logger = logging.getLogger(__name__)

_VALID_REQUEST_ID = re.compile(r"^[A-Za-z0-9._-]{1,128}$")
REQUEST_ID_HEADER = "x-request-id"


class RequestContextMiddleware:
    """Bind a safe request ID, echo it on the response, and emit one completion log."""

    def __init__(self, app: ASGIApp) -> None:
        self.app = app

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return

        supplied = Headers(scope=scope).get(REQUEST_ID_HEADER)
        request_id = supplied if supplied and _VALID_REQUEST_ID.fullmatch(supplied) else uuid4().hex
        token = bind_log_context(request_id=request_id)
        started_at = perf_counter()
        response_status: int | None = None

        async def send_with_request_id(message: Message) -> None:
            nonlocal response_status
            if message["type"] == "http.response.start":
                response_status = message["status"]
                headers = list(message.get("headers", []))
                headers.append((REQUEST_ID_HEADER.encode("ascii"), request_id.encode("ascii")))
                message = {
                    "type": "http.response.start",
                    "status": response_status,
                    "headers": headers,
                }
            await send(message)

        try:
            await self.app(scope, receive, send_with_request_id)
        except Exception as exc:
            logger.error(
                "http.request.unhandled_error",
                extra={
                    "http_method": scope["method"],
                    "http_status_code": 500,
                    "duration_ms": _elapsed_ms(started_at),
                    "error_code": "INTERNAL_ERROR",
                    **exception_log_fields(exc),
                },
            )
            await internal_error_response()(scope, receive, send_with_request_id)
        else:
            route = scope.get("route")
            route_template = getattr(route, "path", None)
            logger.info(
                "http.request.completed",
                extra={
                    "http_method": scope["method"],
                    "http_route": route_template
                    if isinstance(route_template, str)
                    else "unmatched",
                    "http_status_code": response_status,
                    "duration_ms": _elapsed_ms(started_at),
                },
            )
        finally:
            reset_log_context(token)


def _elapsed_ms(started_at: float) -> float:
    return round((perf_counter() - started_at) * 1_000, 3)
