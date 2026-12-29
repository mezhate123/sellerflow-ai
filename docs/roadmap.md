# Roadmap and acceptance evidence

Milestones are vertical slices ordered to reduce the risk that later AI or platform work hides an
unreliable foundation. Dates are deliberately absent; each step is accepted on evidence.

## M0: Engineering foundation (locally verified; hosted CI green)

- [x] Python 3.12 project with uv, `pyproject.toml`, committed `uv.lock`, `src/sellerflow` layout,
  console/ASGI entry points, and hatchling build.
- [x] Typed frozen settings with safe defaults and fail-fast validation; JSON/console logging;
  request ID correlation; stable error envelope; structured error sanitization.
- [x] FastAPI health probes, generated OpenAPI, OpenTelemetry SDK and OTLP/HTTP exporter setup,
  automatic FastAPI instrumentation, and verified inbound W3C context propagation into a server
  span and log.
- [x] `AGENTS.md`, five validated project Skills, license, README, vision, architecture, ADR,
  glossary, planned state model, API contract, runbook, roadmap, and Java learning notes.
- [x] Chinese contribution guide, PR/issue templates, branch and review ADR, protected `main`,
  required hosted checks, and squash-only collaboration flow.
- [x] Multi-stage non-root Dockerfile, Compose declaration, and GitHub Actions workflow authored;
  hosted CI run `52521931430` passed both the Python quality job and runtime image build job.
- [x] Observed locally: Ruff format/check pass, Pyright strict 0 errors, 21 pytest tests pass, real
  Uvicorn process probed over HTTP with structured logs. GitHub-hosted CI was verified on pushed
  commit `7959693`. The local Docker daemon was unavailable, so local image execution, container
  runtime, and the Compose stack remain unverified; the CI container job builds but does not run
  the image.

Acceptance boundary: this is a solid base for Python service work, not a finished AI product.

## M1: Durable domain and PostgreSQL (next)

Goal: prove business state and persistence before agents exist.

- Define tenant, store connection, product snapshot/version, task, evidence, artifact, approval,
  command, receipt, outbox, inbox, and append-only audit models with explicit invariants.
- Implement the normalized task/command state machines with transition tables, guards, optimistic
  versions or equivalent concurrency control, and idempotent command replay.
- Add SQLAlchemy 2 async engine/session lifecycle, Alembic baseline, PostgreSQL JSONB where useful,
  migrations, repository seams, and readiness dependency check.
- Test with real PostgreSQL in CI/Testcontainers or approved service container; verify constraints,
  rollback/commit atomicity, duplicate insert races, stale writes, and restart persistence.
- Acceptance evidence: transition matrix tests, migration upgrade/downgrade or clean baseline
  proof, concurrent duplicate request yields one task, audit/outbox atomic with state change.

## M2: Shopify contract and real development-store verification

Goal: isolate platform I/O and validate assumptions against the official API.

- Verify the current official Shopify GraphQL Admin API version, auth model for the chosen app,
  scopes, rate-limit behavior, draft/publish/unpublish semantics and identifier fields. Lock docs
  version in an ADR; never guess field names.
- Define platform-neutral typed operations and a Shopify adapter using `httpx` with managed pools,
  explicit timeouts, response/error mapping, and OTel instrumentation. Use official GraphQL schema
  or code generation where justified.
- Start with read-only smoke tests against an authorized development store, then explicit authorized
  draft create/publish/read-back/unpublish/read-back evidence. Store only sanitized receipts.
- Fault-inject timeout before/after commit, malformed/partial GraphQL errors, throttling, auth denial,
  and duplicate identity. Do not classify all GraphQL 200 responses as success.
- Acceptance evidence: cassette/fake contract tests plus dated sanitized real receipts showing the
  full remote transition on a dedicated test product. No real secret enters Git or chat.

## M3: LangGraph workflow, structured agents, and restart recovery

Goal: make the governed task loop resumable and explainable.

- Research and lock current compatible LangChain/LangGraph/PostgreSQL checkpointer packages;
  record actual APIs and durability semantics in an ADR.
- Implement typed StateGraph with evidence analysis, draft, independent review, deterministic
  routing/rework bounds, and approval interrupt/resume. Start with scripted model doubles.
- Integrate real model providers behind a typed adapter with structured Pydantic outputs, versioned
  prompts/models, input evidence references, validation/rework, usage/cost/latency records, and
  secret-safe configuration. No external write tool is exposed to a model.
- Add Redis/Celery only as idempotent wakeup/resume delivery carrying W3C context. Celery never
  performs domain writes directly. Add transactional outbox wakeup after business commit.
- Acceptance evidence: process stops during graph and restarts from checkpoint; approval interrupt
  resumes after a controlled long delay and rejects stale versions; duplicate delivery creates one
  command/artifact; golden samples measure schema pass rate, violations, rework, and edit distance.

## M4: Policy, Tool Gateway, reconciliation, and audit (complete real lifecycle)

Goal: close evidence -> artifact -> approval -> reliable real effect -> read-back with accountable
governance.

- Implement versioned deterministic rules for data completeness, price/margin bounds, risk,
  category constraints, and output validation. Persist decision inputs/reasons and mandatory
  approval policy.
- Implement authenticated human approval/rejection/cancel, least privilege and tenant/store scope,
  audit/outbox events, signed webhook delivery with replay protection, and approval expiry/revocation.
- Implement durable gateway commands with local idempotency keys, attempts, receipts, retry budget,
  unknown outcome, scheduled reconciliation, manual resolution/escalation, and outbox relay.
- Run development-store end-to-end lifecycle: create draft, publish, verify, pause/unpublish,
  verify, with injected duplicate requests and lost responses demonstrating one remote effect and
  truthful final state. Capture sanitized timeline/audit and receipt evidence.
- Acceptance evidence: full fault-injection matrix, restart between commit/claim/send/receipt,
  no blind retry of unknown, signed webhook tamper/replay rejection, audit reconstructs decisions.

## M5: Production operations and open-source release

Goal: make self-hosting and contribution credible.

- Finish OTel across SQLAlchemy, httpx, Celery headers, LangGraph nodes, agents, policy, gateway,
  reconciliation and webhook boundaries. Add Prometheus metrics with bounded labels and useful
  alerts/dashboards or documented queries. Add OTLP collector/Jaeger deployment as local profile.
- Complete Docker multi-service deployment, non-root/read-only-friendly runtime, migrations job or
  entrypoint strategy, health/readiness, graceful shutdown, resource limits, backup/restore notes.
- Add failure drills, load/soak bounds appropriate to a small service, dependency vulnerability and
  secret scanning, dependency update policy, CI PostgreSQL/Redis/container tests, release workflow.
- Publish clear README with architecture, animated or static demo evidence, screenshots of real
  sanitized shop states if appropriate, API examples, configuration, troubleshooting, known limits,
  CONTRIBUTING, CODE_OF_CONDUCT, SECURITY policy, issue templates, changelog and versioning.
- Acceptance evidence: fresh-clone quick start, CI green on published commit, container verified,
  sanitized real end-to-end evidence bundle, recovery/runbook drill record, optional MCP adapter
  only as a thin call into existing application services.

## Deferred until a concrete need is measured

Temporal or stronger distributed execution, Amazon SP-API connector, multi-market expansion,
autonomous pricing, A/B creative optimization, additional agent roles, managed LangSmith dependency,
multi-region active-active deployment, and public marketplace integrations.
