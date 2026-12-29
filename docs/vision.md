# Vision, scope, and principles

## Why SellerFlow AI exists

Commerce teams have product facts in an ERP or PIM, operational intent in a back office or agent,
and execution in a storefront platform. AI can draft persuasive content and identify missing
evidence, but a plausible answer is not authorization to change a live listing. SellerFlow AI is
the execution boundary between those systems. It evaluates evidence, generates reviewable
artifacts, enforces deterministic policy, obtains accountable approval, performs remote actions
reliably, reads back what happened, and preserves an audit trail.

The working name is SellerFlow AI. The category is a **CommerceOps AI execution service**. It is
not a marketplace analytics product and does not promise profitable product selection.

## Who it serves

Upstream callers are ERPs, operator back offices, other agents, and workflow systems. They supply
tenant and store context, product facts, costs, inventory signals, approved media references, and
an explicit business intent such as "prepare this product for sale" or "pause this listing". They
receive durable task identities, typed status and evidence, approval requests, signed events or
webhooks, and execution evidence. A later MCP server can expose the same application services as
tools; it must not duplicate domain logic.

## Ownership boundary

| SellerFlow owns | Upstream or external systems own |
| --- | --- |
| Evaluation and listing tasks and their transitions | Product master data and authoritative costs and inventory |
| Evidence snapshots and normalized observations | Original media, ERP/PIM records, market-data licensing |
| Typed AI artifacts, prompt/model/policy versions, usage records | Model provider accounts and underlying model behavior |
| Deterministic policy outcomes, approvals, overrides | Operator identities and role sources such as an IdP |
| Execution commands, receipts, unknown outcomes, reconciliation | The commerce platform's actual catalog state |
| Transactional outbox events, signed webhooks, audit records | Delivery and retry behavior inside downstream systems |
| LangGraph runtime checkpoints and recovery metadata | Upstream workflow engines, if any |

SellerFlow does not rebuild ERP procurement, orders, warehouse operations, customer service, or
advertising in v1. It does not store more product or customer data than an operation requires.

## The first complete loop

```text
product facts -> evidence and risk analysis -> AI listing draft -> deterministic rules and
independent risk review -> human approval -> create platform draft -> publish -> read-back
confirmation -> pause/unpublish -> read back again -> audit, events, webhooks
```

Three agents have different responsibilities: a market/evidence analyst identifies supported
claims and gaps; a listing writer proposes structured content; an independent risk reviewer looks
for unsupported claims, missing attributes, contradictions, and policy concerns. They do not hold
free-form group chats and they do not own hard limits. Margin, price bounds, completeness
thresholds, listing state limits, and whether approval is mandatory are deterministic code.

## Principles used to settle design questions

1. **Probabilistic proposals, deterministic permission.** Model output is untrusted structured
   input. Schema success is not factual truth and never authorizes a side effect.
2. **Durable state before external effects.** Local intent is committed before sending a write.
   A timeout after possible acceptance is `unknown`, not `failed`, and reconciliation precedes any
   retry.
3. **One orchestration runtime.** LangGraph owns graph execution; Celery is only an at-least-once
   trigger. Neither replaces the business state machine or audit ledger.
4. **Evidence over assertion.** Conclusions cite persisted evidence or deterministic calculations.
   A remote success cites an authoritative receipt or read-back.
5. **Small real loop before breadth.** One reliable lifecycle on one authorized Shopify
   development store is more valuable than many shallow connectors. Amazon SP-API is future work.
6. **Observable by construction.** A request can be followed through async boundaries with W3C
   trace context. Logs, metrics, traces, and audit serve different purposes.
7. **Safe defaults and honest documentation.** Secrets never enter the repository or chat. Docs
   distinguish implemented, tested, planned, and externally verified behavior.

## What success means

M0 establishes a typed, deployable-by-artifact service boundary with passing automated checks.
Final v1 acceptance additionally requires authenticated tenant-scoped API calls, durable async
workflows recoverable across process restarts, a human interrupt that survives hours, idempotent
task and write handling, explicit unknown/reconciliation behavior, bounded retry or escalation,
complete versions and audit evidence, Docker deployment, fault-injection tests, CI, run
documentation, and sanitized evidence from a real authorized Shopify development store. See
[roadmap.md](roadmap.md) for milestone status. None of the final acceptance is implied by the M0
test count.

## Explicit non-goals

- Guaranteed profit, sales, ranking, or compliance outcomes.
- Unauthorized scraping, CAPTCHA solving, stealth browsers, anti-detection, or rate-limit evasion.
- Unrestricted LLM tools that can publish, delete, price, or stop listings directly.
- A general-purpose ERP, PIM, order management, or multi-agent chat platform.
- Running two workflow engines or several overlapping agent runtimes in v1.
- A hard dependency on a paid proprietary tracing or evaluation service for core self-hosting.
