import re

import httpx

from sellerflow.api.middleware import REQUEST_ID_HEADER
from sellerflow.observability.context import get_log_context


async def test_valid_request_id_is_preserved_for_distributed_correlation(
    client: httpx.AsyncClient,
) -> None:
    response = await client.get("/health/live", headers={REQUEST_ID_HEADER: "edge.gateway-42_A"})

    assert response.headers[REQUEST_ID_HEADER] == "edge.gateway-42_A"


async def test_missing_or_invalid_request_id_is_replaced(client: httpx.AsyncClient) -> None:
    missing = await client.get("/health/live")
    invalid = await client.get(
        "/health/live", headers={REQUEST_ID_HEADER: "contains spaces and <html>"}
    )
    too_long = await client.get("/health/live", headers={REQUEST_ID_HEADER: "x" * 129})

    for response in (missing, invalid, too_long):
        generated = response.headers[REQUEST_ID_HEADER]
        assert re.fullmatch(r"[0-9a-f]{32}", generated)
    assert missing.headers[REQUEST_ID_HEADER] != invalid.headers[REQUEST_ID_HEADER]


async def test_request_context_is_cleaned_up_after_response(client: httpx.AsyncClient) -> None:
    await client.get("/health/live", headers={REQUEST_ID_HEADER: "cleanup-check"})

    assert get_log_context() == {}
