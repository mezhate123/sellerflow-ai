# HTTP API contract at M0

Base URL for local runs: `http://127.0.0.1:8000`. Machine-readable OpenAPI is served at
`/openapi.json`; interactive Swagger UI is at `/docs`. Redoc is disabled at M0. The target API is
additive and versioned under `/api/v1` when task endpoints arrive; health probes remain unversioned.

## Implemented endpoints

| Method | Path | Purpose | Success |
| --- | --- | --- | --- |
| GET | `/health/live` | Process liveness; does not check downstream systems | `200` JSON health payload |
| GET | `/health/ready` | Can receive traffic; M0 has no external dependencies to probe | `200` JSON health payload |
| GET | `/openapi.json` | Generated OpenAPI 3 document | `200` |
| GET | `/docs` | Swagger UI loaded from the CDN defaults of FastAPI | `200` HTML |

Both health endpoints return:

```json
{"status":"ok","service":"sellerflow-ai","version":"0.1.0"}
```

`/health/ready` will include dependency checks as PostgreSQL, Redis, and secret/config prerequisites
are added. It must not return ready when a required dependency makes work impossible. Do not probe
an LLM or commerce platform on every Kubernetes readiness check; those are circuit-breaker and
operational signals, not process readiness.

## Correlation headers

- `X-Request-ID` (optional inbound): caller-supplied correlation identifier. Accepted only when it
  matches `[A-Za-z0-9._-]{1,128}`. Missing or invalid values are replaced with a generated 32-digit
  lowercase hexadecimal ID. The effective value is always returned as `X-Request-ID` on
  application responses, including errors produced by the application.
- `traceparent` (optional inbound): W3C Trace Context sampled trace accepted by OpenTelemetry
  instrumentation when tracing is enabled. A valid parent makes the server span and request log
  share its trace ID. This is correlation, not authentication.
- Request IDs are echoed as observability metadata only. They are never used for authorization,
  tenancy, idempotency, rate limiting, or deduplication.

The correlation ID is not logged with raw path/query/body. Matched route templates such as
`/health/live` are logged; unknown raw paths are replaced by `unmatched`.

## Error envelope

All application errors use one JSON shape:

```json
{
  "error": {
    "code": "NOT_FOUND",
    "message": "Not Found",
    "request_id": "8f7f5a3a60a14c769af7d4211d4d22d1"
  }
}
```

| Status | `code` | Meaning |
| --- | --- | --- |
| 404 | `NOT_FOUND` | No route/resource at this path |
| 405 | `METHOD_NOT_ALLOWED` | Method unsupported for route; preserves `Allow` |
| 422 | `VALIDATION_ERROR` | Request/path/query validation failed; rejected input is not echoed |
| Other 4xx raised as HTTP error | `HTTP_ERROR` | Framework/application HTTP error mapped to envelope |
| 500 | `INTERNAL_ERROR` | Unexpected error; response exposes only the generic message |

Validation logs retain only safe counts. Unexpected-error logs retain exception type and frame
locations without messages or source lines. Clients should use `code` for program logic and
display `message` to operators; `request_id` connects a report to server logs.

## Not yet part of the contract

Authentication/principal context, tenant/store scoping, `/api/v1` task creation and queries,
`Idempotency-Key`, approvals, pause/resume/cancel, evidence and timeline endpoints, signed webhooks,
rate-limit headers, and MCP adapters are planned. This document will specify them with each
milestone; they must not be inferred from this M0 page. No API key or real credential is accepted
or required by M0.
