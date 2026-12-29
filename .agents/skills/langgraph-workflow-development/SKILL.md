---
name: langgraph-workflow-development
description: Design and implement SellerFlow's typed LangGraph StateGraph, persistence, recovery, conditional routing, and human interrupts. Use when adding workflow state or nodes or changing checkpoint/resume behavior; not for generic FastAPI changes or direct connector writes.
---

LangGraph is the selected orchestration runtime but is not installed at M0. Before the first
workflow change, verify current official LangChain/LangGraph documentation and stable versions,
then add and lock the packages. The December 2026 documentation review confirmed
`AsyncPostgresSaver`, durability modes `exit`/`async`/`sync`, and `interrupt` with
`Command(resume=...)`; recheck exact APIs against the version actually locked.

## Model the business state first

1. Update the domain state machine and glossary before drawing a graph. A graph node is not a
   domain state. Persist business status, command IDs, approvals, receipts, and audit events in
   our tables; checkpoints are runtime recovery data in separately managed tables.
2. Define a typed `TypedDict` state (or typed Pydantic/dataclass where appropriate). Keep payloads
   small: identifiers, versions, classifications, and references to persisted artifacts. Use
   explicit reducers only where concurrent updates are possible; do not store secrets or large
   raw payloads in checkpoints.
3. Write deterministic routing as pure functions over typed state. Encode exactly which inputs
   force rework, approval, safe stop, or escalation. Preserve uncertainty as a state; never let a
   missing model field silently become a positive business decision.
4. Use explicit nodes and conditional edges for the v1 loop. Subgraphs need a clear ownership
   boundary. Avoid cyclic graphs without a bounded attempt count and terminal escalation path.

## Side-effect boundaries

- LLM calls can be retried only as idempotent generation attempts with recorded model/prompt
  version, usage, raw structured output reference, validation outcome, and attempt count. Persist
  an accepted artifact before downstream nodes depend on it.
- Never place a remote commerce write directly inside nondeterministic graph replay. A node may
  commit a typed command intent and transactional outbox record; a gateway worker performs the
  write using that stable command ID. Replaying the node must reuse the command, not issue another.
- Put the approval interrupt at a durable boundary. On resume, reload approval and resource
  versions by ID rather than trusting a stale object captured before the pause. Re-authorize the
  actor and reject expired or superseded approval.
- Use the database checkpointer with an async connection pool whose lifecycle follows the worker
  process. Verify whether to use `sync` durability for side-effect boundaries based on the locked
  official semantics; `exit` alone cannot recover a crash mid-run.
- Celery messages carry only delivery metadata and W3C trace context. A delivery loads durable
  state and resumes or starts the correct graph idempotently. Duplicate delivery must not create a
  second workflow or command.

## Tests that prove reliability

- Pure unit tests for state validation, reducers, routing, loop limits, and terminal states.
- Scripted fake agents for happy paths, schema-invalid output, factual conflicts, policy denial,
  and exhausted rework.
- Interrupt/resume tests that show no protected node runs before approval and that rejection,
  cancellation, timeout, and changed resource versions cannot execute.
- PostgreSQL checkpointer integration tests for pause, new graph/runtime instance, resume, and
  duplicate delivery. In-memory checkpoint tests do not prove restart recovery.
- Inject crashes before and after a command commit and after an external write; assert exactly one
  side effect, or an `unknown` outcome awaiting reconciliation.

## Checklist

- [ ] State, transitions, retries, and terminal outcomes are documented.
- [ ] Every loop is bounded; human and failure exits are tested.
- [ ] Checkpoint schema and business schema have separate migration ownership.
- [ ] No model output authorizes its own external write.
- [ ] Version-specific APIs came from primary docs and the lockfile records them.
