# ADR-0001: Technology stack for SellerFlow AI v1

- Status: Accepted; foundation implemented at M0, runtime components staged by roadmap.
- Date: 2026-12-29
- Deciders: SellerFlow AI project owner and implementation collaborator.

## Context

The owner has roughly two years of Java backend experience, including Spring Boot, Spring AI,
multi-agent tools, and a custom rule-orchestrated auction shopping assistant. SellerFlow AI is a
new Python service intended to demonstrate Python AI service engineering, durable workflow
execution, governance of probabilistic output, reliable commerce side effects, and distributed
observability. The project must remain explainable, self-hostable, and narrow enough to finish a
real vertical slice.

The first real external target is an authorized Shopify development store using the official
GraphQL Admin API. Product facts come from upstream or licensed sources. No claim of real Amazon
operations is made, and the project does not guarantee profitable selection.

## Decision

| Concern | Choice | Reason and boundary |
| --- | --- | --- |
| Language and tooling | Python 3.12+, `uv`, `pyproject.toml`, committed `uv.lock`, `src/` layout, hatchling | One reproducible environment and build story. The verified M0 interpreter is CPython 3.12.16. |
| Quality | Ruff format/lint, Pyright strict, pytest, pytest-asyncio, typed httpx ASGI tests | Fast local feedback and explicit internal types; Pydantic validates external boundaries. |
| API | FastAPI, Uvicorn, Pydantic v2, OpenAPI | Thin async HTTP adapter with generated contract and strong boundary validation. |
| AI and orchestration | LangChain for model integration and LangGraph low-level `StateGraph` for durable execution | One ecosystem, explicit typed state and edges, interrupt/resume and PostgreSQL checkpoint recovery. Old `AgentExecutor` is not the main runtime. |
| Checkpoints | `AsyncPostgresSaver` from the compatible LangGraph PostgreSQL package, with pinned versions | Durable recovery across workers. Checkpoint tables are separate from business Alembic migrations. Exact version and durability settings are verified when M3 adds the dependency. |
| Business store | PostgreSQL, SQLAlchemy 2 async, Alembic, JSONB for structured evidence | Transactions, constraints, JSON evidence, and explicit migrations owned by our service. Sensitive data is minimized before storage. |
| Async delivery | Redis + Celery workers only for start/resume/scheduled wakeups | At-least-once delivery is sufficient and forces idempotent handlers. Business steps stay in domain state and LangGraph. |
| External I/O | `httpx` behind typed connectors/gateway | Explicit pools/timeouts, typed errors, W3C injection, and a single governed write path. |
| Observability | OpenTelemetry SDK, OTLP/HTTP exporter, FastAPI/SQLAlchemy/httpx/Celery instrumentation when present, manual business spans, Prometheus metrics, structured logs | Vendor-neutral traces. Local Jaeger is a viewer. LangSmith is optional for LLM debugging/evaluation and never required for core execution. |
| Packaging and operation | Docker multi-stage image, Compose for local dependencies, GitHub Actions CI | Reproducible deployment artifact and automated quality gates. |
| License | MIT | Permissive reuse and contribution. Study of other projects does not copy incompatible code. |

The M0 lock resolution was verified on 2026-12-29 with CPython 3.12.16. Principal resolved
versions include FastAPI 0.170.2, Starlette 1.11.2, Pydantic 2.14.4, pydantic-settings 2.16.4,
Uvicorn 0.58.0, OpenTelemetry SDK/API 1.46.2, OpenTelemetry instrumentation 0.67b2, httpx 0.29.0,
pytest 9.2.0, pytest-asyncio 1.5.0, Ruff 0.17.8, and Pyright 1.1.414. The lockfile is authoritative
for the full transitive graph; ranges in `pyproject.toml` describe compatibility intent.

## Why not alternatives

- **Temporal plus LangGraph:** two orchestration runtimes duplicate state and operational
  reasoning. Temporal is deferred until concrete distributed execution needs exceed LangGraph.
- **AgentScope Python, PydanticAI, AutoGen, CrewAI, Dify, or Coze as core runtime:** overlaps the
  owner's existing agent experience or introduces another opinionated runtime where auditable
  deterministic workflow is the point. Pydantic itself is used without PydanticAI.
- **Old LangChain `AgentExecutor`:** less explicit than typed graph state and control flow. A
  constrained agent harness can still use LangChain primitives inside a node.
- **LLM tools directly performing writes:** non-deterministic authorization and retry behavior is
  unacceptable for external commerce mutations. Models may propose typed intent only.
- **Flask/Django or Java Spring:** plausible alternatives, but FastAPI fits typed async Python AI
  services. Rebuilding in Java would repeat existing experience rather than extend the portfolio.
- **Amazon SP-API first:** the owner lacks an Amazon seller account and operating knowledge.
  Shopify's official development store gives a legitimate real API path.

## Consequences

- The owner must understand Python tooling, typing, async behavior, and each workflow boundary,
  not merely accept generated code. Each milestone includes a Java comparison and interview notes.
- Celery and Redis do not provide exactly-once business execution. Uniqueness constraints,
  persistent commands, idempotent resume, bounded retries, and reconciliation are mandatory.
- PostgreSQL holds both business and checkpoint data, but their schemas evolve independently.
- OTLP adds exporter dependencies without locking the project to Jaeger or Tempo. An unavailable
  collector must not fail business requests.
- M0 versions are evidence for the foundation only. LangGraph, SQLAlchemy/Alembic, Celery/Redis,
  instrumentation extras, Shopify APIs, and container images still require their own official
  version verification and integration tests before being claimed as done.

## Primary references checked

- uv project workflow, working on projects and GitHub Actions: <https://docs.astral.sh/uv/guides/projects/>
- LangGraph persistence and durability: <https://docs.langchain.com/oss/python/langgraph/persistence>
- LangGraph checkpointers and durability modes: <https://docs.langchain.com/oss/python/langgraph/checkpointers>
- LangGraph human-in-the-loop: <https://docs.langchain.com/oss/python/langchain/human-in-the-loop>
- FastAPI documentation: <https://fastapi.tiangolo.com/>
- OpenTelemetry Python documentation: <https://opentelemetry.io/docs/languages/python/>
- Shopify GraphQL Admin API is the planned official connector interface; pin its API version at M2.
