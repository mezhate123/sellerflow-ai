# Java to Python: project-based learning notes

These notes map ideas you already use to the code in this repository. The goal is to explain the
design and tradeoffs, not merely recognize syntax.

## Tooling map

| Java / Spring world | SellerFlow Python world | What is different in practice |
| --- | --- | --- |
| Maven `pom.xml` + dependency management | `pyproject.toml` project metadata and dependency intent | PEP 621 puts package metadata and tool config in one TOML file. |
| Maven resolved dependency tree / BOM | `uv.lock` | The lock records exact versions and artifact hashes for reproducible installs. Commit it; do not edit by hand. |
| Maven wrapper + local repository | `uv` + `.venv` + uv cache | `uv sync` resolves, downloads, and creates the isolated environment. `.venv` is disposable local output. |
| `mvn package` JAR | hatchling wheel/sdist into `dist/` | `src/` layout prevents accidental imports from the working directory. Hatchling reads version from `src/sellerflow/__init__.py`. |
| Maven Compiler + Checkstyle/SpotBugs | Pyright strict + Ruff | Python runs without a compile phase. Pyright catches type errors statically; Ruff formats and lints fast. Neither replaces runtime validation or tests. |
| JUnit 5 + MockMvc/WebTestClient | pytest + pytest-asyncio + httpx ASGI client | Async tests `await` real ASGI calls in-process with no opened port. Run a subset with `uv run pytest tests/test_errors.py -vv`. |
| SLF4J + Logback JSON encoder + MDC | stdlib `logging` + allowlisted JSON formatter + `ContextVar` | `ContextVar` follows an asyncio task, approximately MDC for async requests. Always reset its token in `finally`. JSON goes to stdout for the platform collector. |

Useful commands: `uv run python --version`, `uv tree`, `uv run ruff check src`, `uv run pyright`,
`uv run pytest -k trace -vv --showlocals`. Use `uv run` so the project interpreter and dependencies
are used; global `python` may be a different version.

## Spring Boot to FastAPI and Pydantic

`FastAPI(...)` in `src/sellerflow/app.py` is application runtime assembly. Unlike the container
magic of Spring, `create_app()` is ordinary Python: reading top to bottom shows exactly which
middleware, error handlers, and routes are installed. Tests call the same factory with test
`Settings`, like a Spring test profile without a global static context.

`Settings(BaseSettings)` is `@ConfigurationProperties` plus validation. Environment names use the
`SELLERFLOW_` prefix. `frozen=True` makes instances immutable snapshots; changing environment
requires constructing a new object/process. Pydantic validation failure at startup is analogous to
binding failure that prevents an application context starting.

Pydantic models at HTTP boundaries resemble DTOs with Bean Validation, but validation happens
during model construction and yields structured details. Internal domain code can use typed
dataclasses or models when needed. Do not confuse Pydantic runtime checks with Pyright static
analysis: Pyright does not execute your program, and Pydantic does not type-check every internal
value. Tests prove behavior neither fully guarantees.

`lifespan` replaces `@PostConstruct`/`@PreDestroy`-style setup for process resources. Async context
managers guarantee teardown in `finally`. At M0 it logs start/stop and flushes OTel; later it will
own async database pools, HTTP clients, and checkpoint saver resources. Create resources per
process, not per request.

FastAPI dependency injection (`Depends`) is closer to method-argument wiring than field injection.
Use it for auth principal, tenant/store context, and session/unit-of-work providers when needed.
Keep route functions thin like `@RestController` methods; put orchestration and transactions in
application services rather than piling annotations onto controllers.

## Async, context, and the middleware ordering lesson

The API runs on one asyncio event loop. `async def` is valuable when awaiting nonblocking I/O
(database pool, httpx, worker wakeup). CPU-heavy or synchronous blocking work inside a route would
stall other requests on that loop. Do not assume adding `async` makes blocking code concurrent.
Python asyncio is closer to a single event loop than to one OS thread per Spring request; compare
virtual threads only carefully.

`RequestContextMiddleware` implements raw ASGI, like a servlet filter that receives request and
response events directly. It must wrap the exception because Starlette's outer server-error layer
produces an unhandled 500 only after inner user middleware unwinds. When our first version re-raised,
the 500 lost the request ID header and its error log lost the bound request ID. The test with
`secret-database-password` made that visible. We now log a sanitized error and render the public
envelope before leaving the bound context. This is a concrete debugging story for interviews.

Ordering also matters for tracing. Starlette applies the last-added middleware as the outer layer.
`create_app` adds correlation first, then OpenTelemetry FastAPI instrumentation. The active server
span therefore surrounds the correlation middleware when it logs. The W3C test asserts the trace ID
on both finished span and JSON log; reversing the order would break the log assertion.

## Error handling and privacy

FastAPI exception handlers are analogous to `@ControllerAdvice`, but the outer server-error layer
runs outside user middleware. Our middleware is the final guard for unexpected route exceptions;
registered handlers still cover validation and HTTP errors. The stable envelope mirrors a typed
API error DTO with code, sanitized message, and correlation ID. Never return `str(exception)` for
an unexpected 500.

Logging `logger.exception` normally preserves the exception message. That is useful locally and
dangerous when messages include DSNs, tokens, or payload values. Our first sanitized traceback used
`traceback.format_list`, but tests showed it still included the raising source line containing the
secret. The final formatter records only exception type and file/line/function frames. Tests attach
a real JSON formatter handler and assert the secret is absent. Security behavior needs assertions.

The log formatter reads an allowlist, not `record.__dict__`. Structured logging must not turn
arbitrary request data into fields by accident. `request_id` is observability data only, never
authentication or idempotency proof.

## Observability mapping

OpenTelemetry's API/SDK split resembles an instrumentation facade with a configurable exporter.
`TracerProvider` owns processors/exporters like a managed tracing pipeline. `FastAPIInstrumentor`
is the analogue of attaching a servlet/WebFlux filter automatically. The in-memory exporter in
tests is like a test span exporter or `SimpleMeterRegistry`: it observes emitted spans without
network or Jaeger.

Manual spans come later around business steps. Automatic spans know HTTP and SQL calls; they do
not know whether an approval resumed a stale plan or reconciliation resolved an unknown outcome.
Those need explicit spans and attributes. Propagation injects/extracts W3C headers at HTTP and
message boundaries, like passing trace headers through Kafka/Celery templates. M0 proves inbound
extraction only; do not claim the whole distributed chain is instrumented yet.

## Self-test questions and short defensible answers

1. **Why use uv and commit a lockfile if pip works?** The lock gives reproducible transitive
   versions/hashes across machines and CI; uv resolves/downloads quickly and manages the exact
   Python toolchain without relying on global Python 3.9.
2. **Why both Pyright and Pydantic?** They operate at different times. Pyright analyzes internal
   annotations before deployment; Pydantic validates untrusted runtime input at the boundary. Tests
   prove behavior neither fully guarantees.
3. **Why is error handling in middleware if FastAPI has a handler for `Exception`?** Starlette's
   outer server-error middleware sits outside user middleware and handles escaped exceptions only
   after it unwinds. Catching in the correlation layer preserves the response header and bound log
   context. The test with a hidden exception message proves the behavior.
4. **Why can an inbound request ID not be trusted?** It is caller-controlled correlation data.
   We bound its format/length before returning/logging it, do not query by it as identity, and use
   a separate authenticated principal for authorization. Invalid values are replaced.
5. **What does the W3C test actually prove?** A valid `traceparent` on an in-process ASGI request
   yields an exported OTel server span and JSON log with the same trace ID. It does not prove an
   OTLP collector is reachable or outbound writes propagate context.
6. **Why not log full exception stacks?** Exception messages and raising source lines can contain
   sensitive values. Type plus frame location usually identifies the defect; local debuggers can
   inspect live state under developer control. We tested that a secret literal is absent.
7. **Why are health endpoints not proof of durable readiness?** M0 has no external dependency.
   Once PostgreSQL/Redis are required, readiness must check them; readiness never probes every LLM
   or commerce platform.
8. **What remains unproven in M0?** Docker image/runtime and hosted CI execution were not run;
   nothing durable or AI exists yet. Verified evidence is local quality gates, tests, and an actual
   Uvicorn HTTP probe.

## What to be able to demonstrate next

For M1, draw the task/command transition table, point to the transaction that commits business
state with audit/outbox, explain a duplicate-key race at the database constraint, and show a
restart test. If you can explain those before adding agents, later LangGraph and Shopify stories
will rest on a strong foundation.
