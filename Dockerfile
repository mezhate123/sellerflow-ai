# syntax=docker/dockerfile:1.7

FROM ghcr.io/astral-sh/uv:0.14.0 AS uv

FROM python:3.12.16-slim-bookworm AS builder
COPY --from=uv /uv /uvx /bin/
ENV UV_COMPILE_BYTECODE=1 \
    UV_LINK_MODE=copy \
    UV_PYTHON_DOWNLOADS=never
WORKDIR /app
COPY pyproject.toml uv.lock README.md LICENSE ./
COPY src ./src
RUN --mount=type=cache,target=/root/.cache/uv \
    uv sync --locked --no-dev --no-editable

FROM python:3.12.16-slim-bookworm AS runtime
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PATH="/app/.venv/bin:$PATH" \
    SELLERFLOW_HOST=0.0.0.0 \
    SELLERFLOW_PORT=8000
RUN groupadd --gid 10001 sellerflow \
    && useradd --uid 10001 --gid sellerflow --no-create-home --home-dir /app \
       --shell /usr/sbin/nologin sellerflow
WORKDIR /app
COPY --from=builder --chown=sellerflow:sellerflow /app/.venv /app/.venv
USER sellerflow
EXPOSE 8000
HEALTHCHECK --interval=30s --timeout=3s --start-period=5s --retries=3 \
    CMD ["python", "-c", "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8000/health/live', timeout=2)"]
CMD ["sellerflow"]
