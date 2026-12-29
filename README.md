# SellerFlow AI

**CommerceOps AI execution service**: a Python microservice that turns upstream product facts and
operator intent into evidence-backed proposals, deterministic policy decisions, accountable human
approval, reliable commerce actions, read-back receipts, and an audit trail.

> **Status: M0 engineering foundation.** The service boundary, observability baseline, tests,
> container definitions, and project Skills are implemented. Durable workflows, AI agents, and
> Shopify execution are planned next and are not implemented yet. This repository makes no claim
> of real Shopify evidence or production commerce readiness at M0.

## Why this project

Probabilistic agents can propose useful content, but a plausible answer is not permission to
change a live listing. SellerFlow separates those responsibilities:

- **Typed agents propose.** Evidence analysis, listing generation, and independent risk review
  produce versioned structured artifacts grounded in supplied facts.
- **Deterministic rules decide.** Completeness, margin, price bounds, risk thresholds, rework
  limits, and approval requirements are ordinary testable code.
- **A durable workflow executes.** The planned LangGraph `StateGraph` owns explicit state,
  conditional routing, bounded loops, human interrupt/resume, and PostgreSQL checkpoint recovery.
- **A Tool Gateway writes safely.** External calls use local command IDs, idempotency, explicit
  timeouts, at-least-once delivery, read-back receipts, and reconciliation for unknown outcomes.
- **Operators can follow and audit every decision.** Correlation, traces, logs, metrics, receipts,
  and append-only audit records answer different questions and remain distinct.

The intended real verification environment is an authorized **Shopify development store** through
the official GraphQL Admin API. Amazon SP-API is future work. SellerFlow does not promise
profitable product selection and does not use stealth scraping or rate-limit evasion.

## What exists now

| Capability | M0 behavior | Evidence |
| --- | --- | --- |
| Reproducible Python project | uv, Hatchling, `src/` layout, Python 3.12.16, committed lockfile | lock installs; all gates run through uv |
| Typed service boundary | Frozen Pydantic Settings, fail-fast validation, safe local defaults | configuration tests |
| Thin FastAPI adapter | Liveness/readiness probes, Swagger UI, generated OpenAPI | ASGI and schema tests |
| Stable error contract | Sanitized `{"error": {code, message, request_id}}` for 404/405/422/500 | handler and unexpected-failure tests |
| Correlation and logging | Bounded/generated `X-Request-ID`, allowlisted JSON logs, async-safe context cleanup | header, cleanup, and log privacy tests |
| OpenTelemetry baseline | OTLP/HTTP exporter setup, FastAPI auto-instrumentation, inbound W3C parent extraction | finished span and log share incoming trace ID |
| Engineering workflow | Ruff, Pyright strict, pytest/pytest-asyncio, async httpx ASGI tests | 21 passed; 0 type errors; lint/format clean |
| Delivery artifacts | Multi-stage non-root Dockerfile, Compose with local Jaeger, GitHub Actions CI | authored; runtime/CI execution not verified on originating host |
| Contributor system | `AGENTS.md`, README, architecture, ADRs, runbook, roadmap, glossary, Java learning notes | five project Skills pass the skill validator |

Not present yet: authentication/tenant isolation, database models/migrations, Redis/Celery,
LangGraph, model calls, policy engine, approvals, connector, Tool Gateway, reconciliation, metrics,
signed webhooks, or real store mutations.

## Quick start

Prerequisites: Python 3.12+ and [uv](https://docs.astral.sh/uv/). uv can install Python itself.

```powershell
git clone <your-repository-url> sellerflow-ai
cd sellerflow-ai
uv sync --all-groups
uv run sellerflow
```

In another shell:

```powershell
$response = Invoke-WebRequest -Uri 'http://127.0.0.1:8000/health/live' -Headers @{'X-Request-ID'='quickstart-1'}
$response.Content
Invoke-RestMethod -Uri 'http://127.0.0.1:8000/health/ready'
```

Open <http://127.0.0.1:8000/docs> for OpenAPI. The default process emits allowlisted JSON logs and
configures OTLP/HTTP export to `http://localhost:4318/v1/traces`; absence of a local collector does
not stop HTTP requests. Set `SELLERFLOW_OTEL_ENABLED=false` for a quiet local process or copy
[`.env.example`](.env.example) to ignored `.env`. No real credential is needed at M0.

## Quality gates

```powershell
uv run ruff format --check .
uv run ruff check .
uv run pyright
uv run pytest
```

The originating Windows host observed `21 passed`, `0 errors, 0 warnings, 0 informations` from
Pyright strict, and `All checks passed!` from Ruff. A real Uvicorn process was also started and
probed; see [the runbook](docs/runbook.md). Docker was authored but not executed because the local
Docker daemon was unavailable, and GitHub-hosted CI cannot be verified until the repository is
pushed.

## Architecture at M0

```mermaid
flowchart LR
    Caller[HTTP caller] -->|request + traceparent| OTel[OTel FastAPI instrumentation]
    OTel --> Corr[RequestContextMiddleware]
    Corr --> Routes[health routes]
    Corr --> Errors[sanitized error envelope]
    OTel -. active span IDs .-> Logs[allowlisted JSON logs / stdout]
    Corr -. request_id .-> Logs
    OTel -->|OTLP HTTP when enabled| Backend[Jaeger or any OTLP backend]
```

Read [architecture.md](docs/architecture.md) for the implemented process and the separately marked
planned v1 system. [ADR-0001](docs/adr/0001-technology-stack.md) explains the full Python, FastAPI,
LangGraph, PostgreSQL, Celery/Redis, httpx, and OpenTelemetry selection and rejected alternatives.

## Repository map

```text
.
|-- src/sellerflow/
|   |-- app.py                 # composition root
|   |-- config.py              # typed environment settings
|   |-- main.py / cli.py       # process entry points
|   |-- api/                   # thin routes, schemas, errors, pure ASGI middleware
|   `-- observability/         # context, JSON logging, OTel setup
|-- tests/                     # behavior, privacy, and telemetry invariants
|-- docs/                      # scope, architecture, ADR, API, runbook, roadmap, learning
|-- .agents/skills/            # five project-specific Codex Skills
|-- AGENTS.md                  # durable contributor and agent rules
|-- Dockerfile, compose.yaml   # runtime artifacts (Docker run unverified here)
|-- pyproject.toml, uv.lock    # dependency intent and resolved reproducibility
`-- .github/workflows/ci.yml   # format, lint, type, test, container build
```

## Roadmap

| Milestone | Outcome |
| --- | --- |
| **M0** | Engineering foundation and inbound observability baseline (this state) |
| **M1** | PostgreSQL domain model, migrations, explicit state machines, transactions and constraints |
| **M2** | Typed Shopify connector contract and sanitized official development-store evidence |
| **M3** | LangGraph workflow, three structured agent roles, durable checkpoint/interrupt, Celery wakeups |
| **M4** | Policy, approvals, governed Tool Gateway, idempotency, reconciliation, audit, signed events |
| **M5** | Full observability, Docker deployment drills, failure injection, release and contribution docs |

Acceptance evidence for every milestone is listed in [roadmap.md](docs/roadmap.md).

## Documentation

- [Vision and scope](docs/vision.md): ownership boundaries, principles, and honest success criteria
- [Architecture](docs/architecture.md): actual M0 boundaries, planned v1 flow, transaction model
- [ADR-0001](docs/adr/0001-technology-stack.md): selected stack, reasons, alternatives, consequences
- [Glossary](docs/glossary.md): evidence, artifacts, approvals, commands, receipts, unknown outcomes
- [Planned state machines](docs/state-machine.md): task lifecycle and reliable command protocol
- [API contract at M0](docs/api.md): probes, correlation headers, error envelope and current limits
- [Runbook](docs/runbook.md): setup, configuration, probes, diagnosis, Docker procedure and limits
- [Java to Python learning notes](docs/learning/java-to-python.md): Spring/JUnit mappings, debugging,
  middleware ordering lesson, and interview self-test questions
- [M0 中文学习交接](docs/learning/m0-zh-CN.md): 用 Java 经验解释关键设计、实际验收与面试自测

## Contributing and security

Read [AGENTS.md](AGENTS.md) before changing behavior; load the matching project Skill under
`.agents/skills/`. Keep milestones small, behavior tested, and documentation synchronized. Never
commit `.env`, access tokens, private store/customer data, or raw provider evidence. Report security
issues privately to the repository maintainers once a public contact is published; do not include
live credentials in an issue.

## License

[MIT](LICENSE) © 2026 SellerFlow AI contributors.
