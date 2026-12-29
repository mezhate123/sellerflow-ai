# Architecture

This page separates the **implemented M0 process** from the **planned v1 system**. Only the first
diagram and its capabilities exist in code today.

## Implemented at M0

```mermaid
flowchart LR
    Caller[HTTP caller] -->|request + traceparent| API[FastAPI process]
    subgraph Process[SellerFlow API process]
        OTel[OpenTelemetry FastAPI instrumentation] --> Corr[RequestContextMiddleware]
        Corr --> Routes[health routes]
        Corr --> Errors[error mapping]
        Routes --> Settings[typed Settings]
        Logs[allowlisted JSON logger]
    end
    OTel -. server span .-> Logs
    Corr -. request_id .-> Logs
    OTel -->|OTLP HTTP if enabled| Collector[local Jaeger or any OTLP backend]
    Logs --> Stdout[container stdout]
```

`sellerflow.main:app` calls `create_app()` once. The composition root configures logging and
settings, registers exception handling and correlation middleware, mounts only `/health/*`, and
then adds OpenTelemetry instrumentation outside the correlation layer. That ordering matters:
the middleware still has an active server span when it emits the completion record. The verified
test proves that an inbound W3C `traceparent` becomes the trace ID on both the finished server
span and the structured log.

Unhandled exceptions inside the application are turned into a single sanitized 500 envelope by
the correlation middleware. This keeps `X-Request-ID` on the response even though Starlette's
outer server-error layer would otherwise create the response after request context unwound.
The error record contains exception type and file/line/function names, never the message or source
line. Regular error handlers return the same envelope for 404, 405, and request validation.

M0 does **not** include PostgreSQL, SQLAlchemy, Alembic, Redis, Celery, LangGraph, agents, LLM
providers, connectors, authentication, metrics, or Docker runtime proof. Readiness currently
means the process has no configured external dependency to check.

## Planned v1 components

```mermaid
flowchart TB
    Upstream[ERP / back office / agent / workflow] -->|REST + API key/OIDC + tenant/store| API[FastAPI adapter]
    API --> App[application services and domain state machine]
    API --> PG[(PostgreSQL: business tables + audit + outbox)]
    API -->|commit task + outbox wakeup| Outbox[outbox dispatcher]
    Outbox -->|trace headers, at-least-once| Broker[Redis / Celery delivery]
    Broker --> Worker[Celery worker trigger]
    Worker --> Graph[LangGraph StateGraph]
    Graph <--> CP[(PostgreSQL LangGraph checkpoints, separate migrations)]
    Graph --> Agents[evidence analyst / listing writer / risk reviewer]
    Agents --> Models[LLM provider via LangChain]
    Graph --> Policy[deterministic policy engine]
    Graph -->|interrupt| Approval[durable approval wait]
    Graph -->|typed command intent| Tx[transaction: command + outbox]
    Tx --> PG
    Outbox -->|command dispatch| Gateway[Tool Gateway]
    Gateway --> Adapter[Shopify Admin GraphQL connector]
    Adapter -->|official API| Store[authorized development store]
    Gateway --> Receipt[(receipt / unknown / reconciliation)]
    Gateway --> Audit[(append-only audit)]
    Graph --> Webhooks[signed outbox events / webhooks]
    API & Graph & Gateway & Adapter --> OTel[OTel SDK + OTLP exporter]
    OTel --> Backend[Jaeger/Tempo or another OTLP backend]
    App & Graph & Gateway --> Prom[Prometheus scrape endpoint later]
```

The diagram is a target decomposition, not a commitment to one module per box. Early milestones
keep components in-process and split packages only when a real boundary appears.

## Data and transaction boundaries

| Boundary | Durable responsibility | Important rule |
| --- | --- | --- |
| Business database | Tasks, evidence references/content, artifacts, policy, approvals, commands, receipts, reconciliation, audit, outbox | Source of truth for business status. State changes and their audit/outbox events commit atomically. |
| Checkpoints | Graph channels and execution position | Recovery cache owned by LangGraph, separately initialized/migrated. Cannot answer "did we publish?" alone. |
| Redis/Celery | Delivery of wakeups and scheduled triggers | May duplicate, delay, or lose a notification. A recovery scan/outbox must still advance durable work. |
| Connector | Translates typed operations and provider responses | No authority to approve, choose retries from unknown, or mutate domain status directly. |

For a remote write, the approved intent is normalized into a command with a stable local ID. The
command row and outbox delivery row are committed together. Dispatch claims work idempotently and
records attempt start before I/O. A known pre-send failure can become retryable; a permanent
rejection is terminal/escalated; an ambiguous send becomes unknown. Reconciliation writes an
observation and explicit resolution rather than guessing. This is the core invariant behind
"exactly one useful external effect" under at-least-once delivery.

## Orchestration and policy

The graph has explicit typed state, bounded decision nodes, conditional edges, a review-rework
loop, one approval interrupt, and terminal success/stop/escalation states. Business rules decide
which path to take based on deterministic completeness, margin, risk, category, and schema
outcomes. LangGraph implements durable execution and resume; it does not choose business policy.

AI outputs are versioned typed artifacts. Each generation records provider/model, prompt version,
schema and evaluation results, input evidence references, token usage, estimated cost, latency,
and attempt. Reviewer findings cite evidence or deterministic rule IDs. A human decision records
actor, timestamp, decision, optional edit delta, and the exact artifact/resource versions seen.

## Observability field conventions

Current logs have fixed correlation fields `request_id`, `trace_id`, `span_id`, `workflow_id`,
`tenant_id`, `job_id`, and `connector`. `bind_log_context()` supplies the latter fields when those
subsystems exist. Allowed HTTP extras are method, matched route template, status, duration, and
safe error code. Unmatched raw paths and query strings are not emitted.

Planned manual spans include `workflow.step`, `agent.generate`, `policy.evaluate`, `approval.wait`,
`command.execute`, `connector.<platform>.<operation>`, and `reconciliation.resolve`. Attribute
names and metric labels will be documented with their emitters so cardinality stays bounded.
Model name and versions, token usage, estimated cost, retry count, platform submission ID, and
outcome class are permitted. Prompts, product payloads, authorization headers, and tokens are not.

## Architectural decisions

Accepted decisions live in [ADRs](adr/0001-technology-stack.md). The M0 stack decision records why
FastAPI, LangGraph, Celery/Redis, PostgreSQL, OpenTelemetry, and uv were chosen together. New
decisions that alter boundaries should add or supersede an ADR.
