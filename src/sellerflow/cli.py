"""Console entry point for running the API without remembering Uvicorn flags."""

import uvicorn

from sellerflow.config import Settings


def main() -> None:
    settings = Settings()
    uvicorn.run(
        "sellerflow.main:app",
        host=settings.host,
        port=settings.port,
        access_log=False,
        log_config=None,
    )
