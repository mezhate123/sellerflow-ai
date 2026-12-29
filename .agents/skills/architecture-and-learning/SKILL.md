---
name: architecture-and-learning
description: Close a SellerFlow milestone by synchronizing architecture, ADRs, state diagrams, runbooks, Java comparisons, and interview explanations with the code and observed evidence. Use for design decisions and milestone reviews; not as a substitute for implementing and testing behavior.
---

# Architecture and learning

The project is successful only when the owner can explain and defend its design. Documentation
is part of the deliverable, but it must describe what exists and distinguish plans from evidence.

## Teaching contract

The owner is a Java backend engineer learning this Python codebase. Follow `AGENTS.md`'s
learning contract for all teaching: explain in Chinese; start from the nearest Java/Spring/Maven/
JUnit/database concept and explicitly identify differences; teach one visible control flow at a
time with a runnable command or test; finish with one or two understanding checks. Do not dump an
entire milestone or expect memorization of unused APIs. Record progress, unconfirmed hands-on
steps, and the next small lesson in `docs/learning/learning-plan.md`.

## When closing a change or milestone

1. Compare the diff with `docs/vision.md`, `docs/architecture.md`, `docs/api.md`,
   `docs/runbook.md`, `docs/roadmap.md`, and the glossary. Update anything whose behavior or
   operations changed. Remove claims for unimplemented features.
2. Record a design decision in `docs/adr/NNNN-short-title.md` when it changes a durable boundary,
   runtime, storage model, trust boundary, operational contract, or hard-to-reverse dependency.
   State context, decision, alternatives, consequences, status, and evidence. Update an old ADR
   by superseding it, not silently rewriting history.
3. Update Mermaid state/sequence diagrams only for real flows. Name the transaction boundary,
   idempotency key, retry/unknown branch, and recovery path where relevant.
4. Add a concrete Java comparison to `docs/learning/java-to-python.md`: what the concept maps to,
   what is genuinely different, and one project snippet or command to inspect. Explain code in
   the repository, not generic Python syntax only.
5. Add interview questions the owner could now be asked and a short defensible answer grounded
   in a test, ADR, metric, or sanitized real receipt. Include a tradeoff and a known limitation.
6. Run all gates again and update the runbook with exactly observed commands and results. State
   what was not run because of missing Docker, credentials, or external services.

## Milestone documentation contract

| Document | Must answer |
| --- | --- |
| vision/scope | Who is served, what is owned, what is explicitly deferred |
| architecture | Current components, boundaries, data ownership, trust boundaries, observability, failure behavior |
| ADR | Why this choice, what was rejected, what it now commits us to |
| API contract | Method/path, auth/tenant context, idempotency, request/response/error, status semantics |
| state machine | States, events, guards, side-effect boundaries, terminal and recovery paths |
| runbook | Start/stop, config, probes, failure diagnosis, retries/reconciliation, secret handling, rollback |
| roadmap | Acceptance evidence per milestone and explicit non-goals |
| learning notes | Java mapping, Python mechanism, debugging commands, interview prompts |

## Review questions

- Can the owner point to the line or transaction that makes duplicate delivery safe?
- What happens after a timeout when the platform committed the write? How is it detected?
- Which decisions are probabilistic proposals, which are deterministic policy, and which require
  a person? What evidence records each?
- Which data is in a checkpoint, which in business tables, and which can be rebuilt?
- What does one trace ID show, and which boundaries are not yet instrumented?
- What tradeoff did we accept at this stage, and what measurable signal would trigger revisiting it?

## Checklist

- [ ] Docs match tested behavior; roadmap separates planned from done.
- [ ] At least one concrete failure/tradeoff is explained, not only the happy path.
- [ ] Java analogies clarify differences rather than implying Python behaves identically.
- [ ] Real external evidence, if referenced, is sanitized and reproducible.
- [ ] The owner has a short explanation, demo command, and questions to self-test.
