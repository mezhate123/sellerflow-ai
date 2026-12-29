import httpx
from fastapi import FastAPI

from sellerflow import __version__
from sellerflow.api.middleware import REQUEST_ID_HEADER


async def test_liveness_returns_stable_contract(client: httpx.AsyncClient) -> None:
    response = await client.get("/health/live")

    assert response.status_code == 200
    assert response.json() == {"status": "ok", "service": "sellerflow-ai", "version": __version__}
    assert response.headers["content-type"].startswith("application/json")
    assert response.headers[REQUEST_ID_HEADER]


async def test_readiness_reports_ready_when_no_dependencies_exist(
    client: httpx.AsyncClient,
) -> None:
    response = await client.get("/health/ready")

    assert response.status_code == 200
    assert response.json()["status"] == "ok"


async def test_routes_work_through_async_asgi(app: FastAPI) -> None:
    transport = httpx.ASGITransport(app=app)
    async with httpx.AsyncClient(transport=transport, base_url="http://test") as async_client:
        response = await async_client.get("/health/live")

    assert response.status_code == 200
    assert response.json()["status"] == "ok"


async def test_openapi_contains_only_real_application_routes(client: httpx.AsyncClient) -> None:
    document = (await client.get("/openapi.json")).json()

    assert set(document["paths"]) == {"/health/live", "/health/ready"}
    assert document["info"]["version"] == __version__
