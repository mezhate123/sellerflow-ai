# SellerFlow AI: contributor and coding-agent guide

SellerFlow AI is a production-oriented CommerceOps execution service. It turns upstream product
facts and operator intent into evidence-backed recommendations, governed actions, external
receipts, and an audit trail. Read `docs/vision.md`, `docs/architecture.md`, and
`docs/roadmap.md` before changing behavior.

## Current state

M0 is the engineering foundation: typed settings, FastAPI health probes, stable error envelopes,
request correlation, allowlisted JSON logs, OpenTelemetry inbound tracing, tests, CI, and a
container image. There is no database, workflow runtime, AI agent, or platform connector yet.
Do not describe planned capabilities as implemented.

## Working agreement

- Work in small vertical milestones. State the acceptance behavior, implement it, test it, and
  update architecture, ADR, runbook, Java comparison, and interview notes in the same change.
- The user has strong Java/Spring/JUnit experience and is learning Python tooling. Explain Python
  mechanisms with concrete Java comparisons. Keep key control flow explicit enough to defend in
  an interview.
- Use Python 3.12+, `uv`, `src/sellerflow/`, Pydantic v2 at boundaries, full type annotations,
  Ruff, Pyright strict, pytest, and pytest-asyncio. The lockfile is committed; change dependencies
  through `uv`, not by hand-editing `uv.lock`.
- Prefer primary official documentation for library APIs and verify version-sensitive behavior
  before implementing it. Lock stable versions that were actually tested.

## Learning and teaching contract

The owner explicitly asked to learn this project through their existing Java backend experience.
Treat this as a standing preference for every new conversation and milestone:

- Explain in Chinese by default. Keep code identifiers, commands, protocol names, and original
  error text unchanged, then explain their meaning in Chinese.
- Anchor a new Python concept to its closest Java/Spring/Maven/JUnit/SQL/transaction counterpart
  before introducing Python-specific syntax. State where the analogy breaks; never imply that,
  for example, asyncio and virtual threads or `ContextVar` and thread-bound MDC are identical.
- Teach just in time along one executable request, state transition, or reliability scenario.
  Do not start with a tour of every framework or dump a whole milestone's code. A lesson should
  answer one concrete question the owner can currently see in the repository.
- Follow a short teaching loop: one-sentence goal; Java mapping; exact files and control flow;
  command or test that makes the behavior observable; important difference or tradeoff; one or
  two questions to check understanding. If the owner cannot answer, revisit only that concept.
- Before code changes, explain the reason and the small boundary to change. After changes, say
  what changed, where to look, how to run it, expected result, and what remains unverified. The
  owner may let us write code, but must be able to explain the design and key decisions rather
  than copy it blindly.
- Maintain `docs/learning/learning-plan.md` after each lesson with observed progress and the next
  small step. Update `docs/learning/m0-zh-CN.md` or later Chinese learning notes when a durable
  Java comparison, debugging lesson, or interview explanation is added. Do not mark a hands-on
  exercise complete until the owner has run it or explicitly confirmed it.

## Architecture rules

- The service owns tasks, evidence, AI artifacts, policy decisions, approvals, execution commands,
  receipts, reconciliation, outbox events, and audit records. Product master data belongs upstream.
- FastAPI is a thin boundary for authentication, validation, task creation, queries, approvals,
  pauses, and webhooks. Business decisions live outside route functions.
- One runtime orchestrates work. The selected runtime is LangGraph `StateGraph`; Celery only
  delivers wakeups/triggers. Do not introduce Temporal or a second agent framework.
- Deterministic rules own hard limits and allow/deny decisions. LLM agents produce typed proposals
  and explanations. Never let a model directly invoke an arbitrary external write tool.
- Persist local intent before a remote write. Use a command identity, pre-write lookup, platform
  idempotency or a unique business key where available, and post-write verification. Timeout after
  sending is `unknown`: reconcile before retrying. Classified transient failure may retry within
  policy; permanent failure stops or escalates to a person.
- Business state is durable in PostgreSQL. Redis/Celery delivery is at least once, so every
  delivery handler must be idempotent. A checkpoint is recovery data, not a substitute for the
  domain state machine or audit log.
- Unknown outcomes, missing evidence, conflicting facts, or stale versions fail closed where a
  wrong write would be unsafe.

## Security and privacy

- Never commit `.env`, tokens, cookies, private shop data, raw webhook payloads, or customer
  information. Do not ask the user to paste secrets into chat. Use local `.env` with test
  credentials or the deployment secret store; commit only `.env.example` names and safe defaults.
- Logs use an explicit allowlist. Do not log request bodies, headers, credentials, full prompts,
  raw product payloads, or arbitrary extra fields. M0 intentionally removes exception messages
  and source text from error logs because either can contain sensitive values.
- Real Shopify verification must target a legally authorized development store through official
  APIs. No CAPTCHA bypass, browser stealth, scraping, or rate-limit evasion.
- Preserve W3C Trace Context across HTTP, Celery messages, outbox events, and outbound calls.
  Correlation IDs are observability data and never authentication or tenancy authorization.

## Commands and quality gates

Run from the repository root:

```powershell
uv sync --all-groups
uv run ruff format --check .
uv run ruff check .
uv run pyright
uv run pytest
uv run sellerflow
```

`uv sync` downloads dependencies and needs network access the first time. Normal tests must not
need Docker, Redis, PostgreSQL, a model provider, a collector, or platform credentials. When
PostgreSQL/Redis integration tests arrive, mark them clearly and keep a unit-test path that still
runs on machines without Docker. Docker execution is currently unverified on the originating
Windows host because its daemon was unavailable.

## Project skills

Load the relevant repository skill before matching work:

| Skill | Use when |
| --- | --- |
| `python-service-bootstrap` | Changing dependencies, configuration, logging, error contracts, package layout, or quality gates |
| `langgraph-workflow-development` | Designing or changing typed workflow state, nodes, edges, checkpoints, or interrupts |
| `reliable-tool-gateway` | Adding a connector, external command, retries, reconciliation, outbox delivery, or audit |
| `observability-and-testing` | Adding spans, metrics, trace propagation, deterministic telemetry tests, or failure injection |
| `architecture-and-learning` | Closing a milestone, recording an ADR, updating diagrams/runbooks, or preparing interview explanations |

Skills describe how to execute within the current architecture; they do not authorize an external
write. Before any real remote mutation, establish the target shop, action, stop condition, and
verification evidence. Prefer the smallest authorized test object and never repeat an ambiguous
write without reconciliation.

## Definition of done for a milestone

Behavior and failure paths have tests; the lockfile is current; Ruff, Pyright, and pytest pass;
docs match observed behavior; new telemetry uses the field conventions; and the final report states
what was actually run and what remains unverified. Do not add a framework or infrastructure
component unless it removes a concrete risk in the current vertical slice.
