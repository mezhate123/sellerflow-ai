---
name: observability-and-testing
description: Add or verify SellerFlow correlation, OpenTelemetry traces, logs, metrics, and tests across API, workflows, workers, agents, connectors, and webhooks. Use when changing instrumentation or proving behavior and failures with deterministic tests.
---

# Observability and testing

Logs explain discrete events, metrics aggregate health, traces follow one execution across process
boundaries, and audit records are durable business evidence. Keep their purposes separate.

## Current implementation (M0)

- `observability/context.py` stores allowlisted correlation fields in a `ContextVar`. Binding
  returns a token; reset it in `finally` to prevent leaking context between async tasks.
- `observability/logging.py` installs one JSON or console handler on `sellerflow`. JSON always
  includes timestamp, level, logger, event, trace/span IDs, and request/workflow/tenant/job/connector
  fields. Only allowlisted extras are serialized.
- `api/middleware.py` accepts a bounded safe `X-Request-ID`, otherwise generates 32 hex characters,
  returns it in the response, logs completion, and converts unhandled exceptions to the public 500
  envelope so the response still carries correlation.
- Error logs include exception type and file/line/function frames. They intentionally exclude
  exception messages and source-code lines, which could contain sensitive values.
- `observability/tracing.py` configures an OTel SDK `TracerProvider` with resource attributes and
  an OTLP/HTTP exporter. FastAPI instrumentation is added after correlation middleware so request
  logs see the active server span. The test seam injects an in-memory exporter; tests disable export.
- A verified test sends W3C `traceparent` and asserts the same trace ID on the finished OTel server
  span and JSON request log. This proves inbound extraction only; propagation through SQLAlchemy,
  outbox, Celery, LangGraph, LLM, and outbound httpx arrives with those components.

## Adding instrumentation

1. Prefer official/OpenTelemetry instrumentation for libraries. For business nodes, policy
   decisions, idempotent commands, reconciliation, and agent calls use spans with stable low-
   cardinality names and attributes from `docs/architecture.md`.
2. Inject trace context into message headers and outbound HTTP. Extract it at worker/callback
   ingress, then attach context to the operation. Never let missing remote context prevent work.
3. Record model/provider, prompt version, token usage, estimated cost, latency, retry count,
   outcome class, command/receipt IDs where safe. Do not record API keys, authorization headers,
   raw prompts, raw product payloads, or unrestricted provider errors.
4. Add counters/histograms only with a clear decision they enable: HTTP requests, workflow
   outcomes and durations, agent schema failures, policy denials, command outcomes, reconciliation
   age, and outbox lag are candidates. Metrics are planned after their emitters exist.
5. Keep OTLP generic through standard endpoint/header configuration. Jaeger is a local viewer,
   not a runtime dependency. LangSmith, if later enabled, is optional and never required for core
   correctness or self-hosting.

## Test practices

- Use `httpx.AsyncClient` with `ASGITransport`; enter `app.router.lifespan_context(app)` explicitly
  when lifespan behavior matters. The project uses typed httpx ASGI tests rather than deprecated
  synchronous compatibility paths.
- Unit tests use fakes and deterministic time/IDs. Inject exporters, clocks, random sources,
  provider clients, and fault plans through explicit seams.
- Verify observable invariants, not private call sequences: one side effect, preserved trace ID,
  no secret substring, correct error envelope, or exact state transition.
- Use PostgreSQL/Redis integration tests when those components exist; in-memory substitutes alone
  cannot prove real checkpoint recovery, transaction isolation, or broker redelivery.

## Commands and checklist

```powershell
uv run pytest
uv run ruff check .
uv run pyright
```

- [ ] Each new cross-boundary operation has correlation and a clear outcome classification.
- [ ] Telemetry schema is allowlisted and contains no secrets or unbounded data.
- [ ] A failing dependency is covered by a deterministic test and has a safe stopping rule.
- [ ] Locally verified behavior is distinguished from behavior requiring Docker or a real provider.
