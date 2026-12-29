# Runbook

## Local prerequisites and environment

The verified originating host had `uv 0.14.0`, Git 2.56.1, and a `uv`-managed CPython 3.12.16.
System Python 3.9 is not used. On this Windows workspace, `uv` tool caches live under ignored
`.uv-cache/`, the interpreter under ignored `.uv-python/`, and the environment under ignored
`.venv/`. These are local artifacts, not repository content.

```powershell
uv sync --all-groups
uv run ruff format --check .
uv run ruff check .
uv run pyright
uv run pytest
```

Expected verified M0 results are recorded in the milestone report: 21 tests pass, Pyright strict
reports no errors, and Ruff format/lint pass. A fresh machine without the local tool caches needs
network access for `uv sync`. The lock permits Python 3.12 through 3.14; only 3.12.16 was executed.

## Start and probe

```powershell
uv run sellerflow
```

Equivalent module entry: `uv run python -m sellerflow`. Defaults bind `127.0.0.1:8000` with
structured logs on stdout. Probe from another shell:

```powershell
$response = Invoke-WebRequest -Uri 'http://127.0.0.1:8000/health/live' -Headers @{'X-Request-ID'='local-runbook-1'}
$response.StatusCode
$response.Headers['X-Request-ID']
$response.Content
Invoke-RestMethod -Uri 'http://127.0.0.1:8000/health/ready'
```

Expected status/content: `200`, echoed `local-runbook-1`, and
`{"status":"ok","service":"sellerflow-ai","version":"0.1.0"}`. Swagger UI is at `/docs`.
The startup JSON event is `service.started`; each HTTP request emits `http.request.completed` with
request/trace IDs, method, route, status, and duration.

## Configuration

Use `.env` locally (ignored) or exported environment variables. `.env.example` documents safe names.

| Variable | Default | Notes |
| --- | --- | --- |
| `SELLERFLOW_SERVICE_NAME` | `sellerflow-ai` | Lowercase resource name, 2–63 characters |
| `SELLERFLOW_ENVIRONMENT` | `local` | `local`, `test`, `staging`, or `production` |
| `SELLERFLOW_HOST` | `127.0.0.1` | Bind host for console entry |
| `SELLERFLOW_PORT` | `8000` | 1–65535 |
| `SELLERFLOW_LOG_LEVEL` | `INFO` | `DEBUG`, `INFO`, `WARNING`, `ERROR`, `CRITICAL` |
| `SELLERFLOW_LOG_FORMAT` | `json` | `json` for operations; `console` for local reading |
| `SELLERFLOW_OTEL_ENABLED` | `true` | Set `false` to skip SDK/exporter setup and instrumentation |
| `SELLERFLOW_OTEL_EXPORTER_OTLP_ENDPOINT` | `http://localhost:4318/v1/traces` | Full OTLP/HTTP traces URL; use HTTPS for a remote secured collector |

Settings are validated and frozen at startup. Invalid ports/enums fail fast; they are not silently
coerced. M0 has no application secrets. Never place real platform tokens in `.env.example`, source,
chat, tests, logs, or evidence.

## Traces and logs

By default the app configures a batch OTLP/HTTP exporter. If no collector is listening, business
requests still work; exporter delivery diagnostics are separate from request completion. For a
quiet local process set `SELLERFLOW_OTEL_ENABLED=false`. To inspect traces, start any compatible
OTLP/HTTP collector such as local Jaeger on port 4318, then call an endpoint with either an existing
valid `traceparent` or none (the SDK generates a trace). Jaeger is not bundled or verified running
here because Docker was unavailable. OTLP gRPC on 4317 is not the configured protocol.

Logs are JSON on stdout. Fields include UTC timestamp, level, logger, event, `trace_id`, `span_id`,
`request_id`, `workflow_id`, `tenant_id`, `job_id`, `connector`, and allowlisted event extras.
When tracing is disabled, active trace IDs are null. Exception logs contain type and frame
locations only. Do not enable arbitrary request-body/header logging while debugging.

## Docker artifacts

The repository includes a multi-stage non-root image and local Compose file. GitHub Actions CI run
`52521931430` on commit `7959693` successfully built the runtime image on an Ubuntu-hosted runner
(the `Container build smoke check` job). That job only proves the image can be built; it does not
start the container. On the originating Windows host the Docker CLI reported client 29.6.1 but
the daemon pipe was unavailable and Docker config access was denied. Therefore **local image
execution, container runtime, and Compose startup remain unverified**. Once a local daemon is
available:

```powershell
docker build -t sellerflow-ai:local .
docker run --rm -p 8000:8000 -e SELLERFLOW_OTEL_ENABLED=false sellerflow-ai:local
docker compose up --build
```

Compose starts the API and optional local Jaeger viewer on ports 8000 and 16686. The API container
sends OTLP to `http://jaeger:4318/v1/traces`. Container health checks use Python's standard library
because the runtime image contains no curl. Treat these commands as documented operational
procedure until a local daemon run is recorded.

## Diagnosis

| Symptom | Check | Safe response |
| --- | --- | --- |
| Startup exits immediately | Full validation message; invalid environment value or occupied port | Correct configuration or choose another port. Never bypass validation. |
| 404 with `NOT_FOUND` | Path/method in OpenAPI; use `request_id` in logs | M0 only has health endpoints. |
| 422 with `VALIDATION_ERROR` | Typed input constraints | Invalid input is intentionally not echoed/logged. |
| 500 with `INTERNAL_ERROR` | Search `request_id` for `http.request.unhandled_error`; inspect sanitized stack frames locally | Fix the defect; do not add raw exception text to public responses. |
| No traces visible | OTel enabled, endpoint path/protocol, collector port, network | Use test in-memory exporter (`uv run pytest tests/test_observability.py`) to separate SDK extraction from export connectivity. |
| Tests import wrong Python | `uv run python --version` and `uv run pytest` | Run through uv; do not install into the system Python 3.9. |

## Current security and recovery limits

M0 has no authentication, authorization, tenant isolation, persistence, or external writes, and
must not be exposed as a production commerce control plane. Incoming request IDs are untrusted
correlation hints. There is no business state to recover or reconcile yet. Those controls arrive
with their milestones and tests; until then the correct incident action is to stop the process,
not invent a retry procedure for effects that do not exist.
