# State machines

This is the planned v1 domain model for M1; no business state machine exists in code at M0. M1
will refine names and enforce transitions with tests and persistence constraints.

## Operator-visible task lifecycle

```mermaid
stateDiagram-v2
    [*] --> queued: accept intent + idempotency key
    queued --> analyzing: worker claims task
    analyzing --> drafting: evidence sufficient
    analyzing --> needs_information: blocking evidence/risk gap
    drafting --> reviewing: structured draft persisted
    reviewing --> drafting: bounded rework and rules allow
    reviewing --> awaiting_approval: policy permits human review
    reviewing --> blocked: policy denies or loop exhausted
    needs_information --> analyzing: new evidence + new version
    needs_information --> cancelled: operator cancels
    awaiting_approval --> executing: approved exact versions
    awaiting_approval --> rejected: human rejects
    awaiting_approval --> cancelled: operator cancels
    executing --> active: publish + read-back confirmed
    executing --> paused: pause + read-back confirmed
    executing --> reconciling: outcome unknown or receipt ambiguous
    executing --> failed: permanent safe failure
    reconciling --> active: confirms active
    reconciling --> paused: confirms paused
    reconciling --> failed: permanent resolution
    reconciling --> manual_action: conflicting/unresolved
    active --> pausing: authorized pause intent
    pausing --> paused: read-back confirms paused
    pausing --> reconciling: outcome unknown
    paused --> paused: repeat pause intent is already satisfied
    rejected --> [*]
    cancelled --> [*]
    failed --> [*]
    manual_action --> reconciling: operator resolves
    blocked --> [*]
```

The M1 deliverable is a normalized transition table: current state, command/event, guard, domain
writes, emitted events, next state, and idempotent replay rule. Self-loops shown above represent
already-satisfied idempotent intent and must be verified by read-back without another write.

## Command and receipt reliability

```mermaid
stateDiagram-v2
    [*] --> prepared: commit normalized command + outbox
    prepared --> executing: worker claims attempt
    executing --> succeeded: authoritative success receipt
    executing --> retryable_failed: classified safe-to-retry
    executing --> permanent_failed: classified definitive rejection
    executing --> unknown: timeout/disconnect after possible send
    retryable_failed --> executing: retry budget/time allows
    retryable_failed --> failed: budget exhausted
    unknown --> reconciling: scheduled or manual trigger
    reconciling --> succeeded: remote effect confirmed exactly once
    reconciling --> retryable_failed: authoritative absence confirmed
    reconciling --> manual_action: ambiguous or duplicate remote effects
    manual_action --> reconciling: operator supplies evidence
    succeeded --> [*]
    permanent_failed --> [*]
    failed --> [*]
```

Claiming an attempt persists attempt-start before I/O. A crash after that write but before a
definitive response is indistinguishable from a timeout and follows the unknown path. Only the
gateway classifies platform results; graph routing and callers consume that classification.

## Durability rules

- Business state changes, corresponding audit, and required outbox records share one transaction.
- Duplicate Celery delivery or graph resume reuses the same workflow/command identity.
- Approval binds to artifact, normalized intent, store account, and remote resource version; stale
  approval cannot authorize a newer plan.
- A read-back must observe the expected remote state before the task reports it.
- Terminal states are explicit; recovery operations never silently turn a terminal fact into a
  new attempt. Re-running intent creates a linked new task/command where policy permits.
