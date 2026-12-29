# Domain glossary

Terms describe the intended commerce domain. Only health, request correlation, errors, logs, and
tracing are implemented at M0; domain records below are planned with M1+.

| Term | Meaning and boundary |
| --- | --- |
| Tenant | Isolation and authorization boundary for a customer organization. A tenant ID in a header is never trusted without authenticated principal claims. |
| Store connection | Authorized link to one external shop/account under a tenant. It identifies credential scope and platform. Shopify store internal IDs are not our primary keys. |
| Operator intent | What an upstream caller asks to accomplish, such as prepare a listing for review or pause it. Intent is not proof that action is allowed. |
| Product fact | Versioned upstream assertion such as title, attributes, cost, inventory, or media reference. Source authority, observation time, and sensitivity matter. |
| Evidence | Persisted observation supporting or contradicting a claim, with source, captured time, scope, and normalized content or reference. Missing evidence is explicit. |
| Artifact | Versioned output from an agent or human, such as evidence assessment, listing draft, or risk review. Artifact knows its producer, schema, input evidence, and versions. |
| Finding | Structured observation about a risk or gap with severity, evidence/rule references, and suggested remediation. |
| Policy decision | Deterministic, versioned allow/deny/require-action outcome from rules and typed facts/artifacts. It records reasons and inputs needed to reproduce it. |
| Approval | Accountable human decision on a specific artifact and resource version. Approval can be rejected, revoked, expired, or superseded; it is not a permanent credential. |
| Listing command | Durable typed intent to perform one external operation on one store and resource. It has a stable local ID and normalized parameters before any network call. |
| Connector | Platform-specific adapter translating typed gateway operations to and from an official API. It returns classified results; it does not own business policy. |
| Tool Gateway | Governed application boundary that authorizes, validates, deduplicates, attempts, records, retries when safe, reconciles, and audits commands. |
| Receipt | Sanitized authoritative evidence returned by or observed about the platform for a command, including remote IDs/state/version where available. |
| Unknown outcome | The request may have reached the platform but no authoritative result is known. This is neither success nor failure and blocks blind retry. |
| Reconciliation | Read-back/comparison process that compares local intent and attempts to authoritative external state and records a justified resolution. |
| Retryable failure | A classified failure where policy can establish no effect occurred and another bounded attempt is safe. |
| Permanent failure | A classified failure that repeating the same input cannot fix, such as invalid authorization or rejected attributes. |
| Transactional outbox | Business rows written in the same database transaction as an event/command delivery record, enabling a relay to publish after commit. |
| Audit event | Append-only, tenant-scoped record of who or what proposed, decided, approved, executed, or reconciled an action, with time and version references. |
| Inbox | Durable deduplication/processing record for an inbound event or webhook so repeated delivery has one effect. |
| Workflow / job | Durable execution of a task through states. A job is the caller-visible async handle; the graph is its resumable execution representation. |
| Checkpoint | LangGraph-owned snapshot of graph channels and position for recovery. It is not the authoritative business status or external receipt ledger. |
| Listing lifecycle | The externally observable states of a product listing, such as draft, active, paused/unpublished. Local task completion and remote listing state are separate concepts. |

## Agent roles

The **evidence analyst** assesses supplied product and market evidence, noting gaps and uncertainty.
The **listing writer** proposes structured listing content grounded in allowed facts. The
**independent risk reviewer** receives the draft and evidence to detect unsupported claims,
contradictions, missing attributes, and rule-relevant concerns. Hard financial and lifecycle
limits stay in deterministic policy code.

## Status language

Use **implemented** for code in the repository, **verified** for behavior demonstrated by a named
test or observed run, **planned** for roadmap work, and **externally verified** only for sanitized
evidence produced by a real authorized provider. Passing unit tests with fakes is never external
verification.
