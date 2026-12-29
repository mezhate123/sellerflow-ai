"""ASGI entry point used by `uvicorn sellerflow.main:app` and containers."""

from sellerflow.app import create_app

app = create_app()
