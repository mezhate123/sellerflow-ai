import json

import httpx
from fastapi import FastAPI

from conftest import RecordCollector
from sellerflow.api.middleware import REQUEST_ID_HEADER
from sellerflow.app import create_app
from sellerflow.config import Settings


async def test_unknown_route_uses_error_envelope(client: httpx.AsyncClient) -> None:
    response = await client.get("/not-a-real-route?token=must-not-be-logged")

    assert response.status_code == 404
    assert response.json() == {
        "error": {
            "code": "NOT_FOUND",
            "message": "Not Found",
            "request_id": response.headers[REQUEST_ID_HEADER],
        }
    }


async def test_method_not_allowed_preserves_protocol_headers(client: httpx.AsyncClient) -> None:
    response = await client.post("/health/live")

    assert response.status_code == 405
    assert response.json()["error"]["code"] == "METHOD_NOT_ALLOWED"
    assert "GET" in response.headers["allow"]


async def test_validation_failure_does_not_echo_input(
    app: FastAPI, client: httpx.AsyncClient
) -> None:
    @app.get("/_test/items/{item_id}")
    async def test_route(item_id: int) -> dict[str, int]:
        return {"item_id": item_id}

    response = await client.get("/_test/items/private-customer-value")

    assert response.status_code == 422
    assert response.json() == {
        "error": {
            "code": "VALIDATION_ERROR",
            "message": "Request validation failed",
            "request_id": response.headers[REQUEST_ID_HEADER],
        }
    }
    assert "private-customer-value" not in response.text


async def test_unexpected_failure_is_sanitized_and_logged_without_exception_message(
    settings: Settings, records: RecordCollector
) -> None:
    app = create_app(settings)

    @app.get("/_test/crash")
    async def crash() -> None:
        raise RuntimeError("secret-database-password")

    transport = httpx.ASGITransport(app=app, raise_app_exceptions=False)
    async with (
        app.router.lifespan_context(app),
        httpx.AsyncClient(transport=transport, base_url="http://testserver") as client,
    ):
        response = await client.get("/_test/crash")

    assert response.status_code == 500
    assert response.json() == {
        "error": {
            "code": "INTERNAL_ERROR",
            "message": "An internal error occurred",
            "request_id": response.headers[REQUEST_ID_HEADER],
        }
    }
    assert "secret-database-password" not in response.text
    error_index = next(
        index
        for index, record in enumerate(records.records)
        if record.getMessage() == "http.request.unhandled_error"
    )
    rendered = records.rendered[error_index]
    payload = json.loads(rendered)
    assert payload["error_code"] == "INTERNAL_ERROR"
    assert payload["request_id"] == response.headers[REQUEST_ID_HEADER]
    assert "RuntimeError" in payload["exception"]
    assert "secret-database-password" not in rendered
