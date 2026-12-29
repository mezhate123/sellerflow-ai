---
name: reliable-tool-gateway
description: Implement or review SellerFlow connectors, typed command execution, idempotency, retry classification, reconciliation, transactional outbox, webhooks, and audit. Use for external writes or delivery reliability; not for ordinary read-only API routes.
---

This skill governs the path from an approved business intent to an observed external effect. No
connector or gateway is implemented at M0. Shopify is the first planned real adapter; keep the
core contract platform-neutral and treat tests/fakes as substitutes only for unit verification.

## Contract before adapter

1. Define typed operations such as create draft, publish, unpublish, and read back the externally
   observable state. Separate the platform adapter from policy, authorization, and orchestration.
2. Validate an operation against typed parameters and an explicit scope allowlist at the gateway.
   Models and raw operator text cannot name arbitrary endpoints, methods, or tools.
3. Record actor, tenant, store, connector/account reference, resource ID, expected version,
   operation, normalized request, correlation fields, and policy/approval references.
4. Re-check that an approval matches the exact normalized intent, target store/account, and
   resource version at execution time. Approval is not a reusable master key.

## Durable command protocol

1. In one database transaction, create or reuse the command and its outbox event. Give the command
   a stable local ID before any network call. Use a uniqueness constraint for idempotency keys
   scoped to actor/tenant/store/operation; the same key with different payload is a conflict.
2. Before a retry or duplicate delivery, load command state. Only a command known to be unsent or
   definitively rejected without effect is retryable. An ambiguous outcome is not retryable.
3. Where the platform offers an idempotency key or a unique business identifier, persist how it
   maps to this command. If it does not, pre-query by that identifier when reliable and choose a
   stable unique marker. Never assume every remote API honors our local key.
4. Classify failures at the adapter boundary: transient retryable (connection never established,
   explicit throttling with a safe retry, certain 5xx before acceptance), permanent (validation,
   authorization, missing resource, conflict), and unknown (timeout or disconnect after request
   bytes may have reached the platform). Preserve provider request ID, HTTP status, and sanitized
   response evidence when available.
5. Retry only the retryable class under a bounded policy with backoff, jitter, and a deadline.
   Unknown transitions immediately to reconciliation. Never wrap a write in an unconstrained
   generic retry loop or retrying HTTP transport.
6. Reconcile by read-back or an authoritative provider record. Matching exactly one effect can
   resolve unknown to confirmed success; absent effect requires enough certainty and a safe retry
   rule; multiple or conflicting effects need compensation/escalation and audit. Persist each
   observation and the resolution decision.
7. Confirm success only from authoritative external evidence, not from a local "sent" flag or a
   model's claim. Publish signed callbacks/events with replay protection and idempotent consumers.

## Evidence, security, and tests

- Audit records are append-only business facts. Logs and traces carry IDs, classifications,
  durations, attempt counts, and sanitized attributes; raw credentials, tokens, customer data, and
  full provider payloads stay out of telemetry.
- Use `httpx` with explicit connect/read/write/pool timeouts and a managed connection pool.
  Instrument outbound calls with W3C propagation. Respect documented rate limits; honor retry
  guidance rather than evading limits.
- Fault-inject at every boundary: failure before send, after remote commit but before response,
  timeout, duplicate delivery, throttling, stale resource version, malformed receipt, and lost
  webhook. Assert side-effect counts through fake platform state.
- Real verification uses only an authorized development store. Capture sanitized evidence:
  action, timestamp, request correlation, returned resource ID, read-back result, and receipt.
  Never put real tokens or private shop/customer data in Git or chat.

## Checklist

- [ ] Remote write is impossible without an authorized, version-matched approved intent.
- [ ] Local intent and outbox commit atomically; delivery is at least once and idempotent.
- [ ] Unknown is distinguishable from failure and cannot enter an automatic retry path.
- [ ] Success and reconciliation decisions cite a receipt or read-back observation.
- [ ] Tests cover duplicates, crash windows, timeouts, permanent failures, and audit completeness.
