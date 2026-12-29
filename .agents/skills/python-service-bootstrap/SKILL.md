---
name: python-service-bootstrap
description: Bootstrap or change the SellerFlow Python service foundation, including uv dependencies, typed settings, FastAPI wiring, error contracts, structured logs, package layout, and quality gates. Use for engineering-hygiene changes; use the workflow or gateway skills for domain execution.
---

Keep the foundation boring, typed, reproducible, and easy to explain to a Java backend engineer.

## Establish the baseline

1. Read `AGENTS.md`, `pyproject.toml`, `src/sellerflow/app.py`, and the relevant docs. Check what
   is already installed; M0 deliberately has no ORM, broker, or workflow runtime.
2. Run `uv run ruff format --check .`, `uv run ruff check .`, `uv run pyright`, and `uv run pytest`
   before editing when the environment is available.
3. For a new dependency, identify the official package and primary documentation, verify Python
   3.12 compatibility and license, then change dependencies through `uv add` or the appropriate
   dependency group. Commit the resulting `uv.lock`; never hand-edit it.

## Conventions

- `pyproject.toml` is the Maven POM equivalent; `uv.lock` is the reproducible resolved graph;
  `.venv` is local output and is ignored. `hatchling` builds the `src/sellerflow` package.
- `sellerflow.app.create_app(settings)` is the composition root. Tests pass explicit settings and
  disable OTLP export. `sellerflow.main:app` is only the process entry point.
- `Settings` uses `SELLERFLOW_` environment variables and Pydantic v2 validation. Add secrets as
  `SecretStr` backed by a secret source when a real integration needs them; never provide a real
  default or expose them in `repr`, logs, OpenAPI, or docs.
- Routes validate and delegate. Put domain behavior in domain/application modules, not in FastAPI
  handlers. Raise typed application errors and map them once to the error envelope.
- Public errors are `{"error": {"code", "message", "request_id"}}`. Do not echo rejected input,
  stack traces, or adapter exception text to callers.
- `bind_log_context` is async-safe and returns a token; always reset it in `finally`. The JSON
  formatter emits fixed fields plus allowlisted extras. Never enable arbitrary `extra` serialization.
- Keep Python 3.12+ syntax and complete annotations. Pydantic validates external data at the
  boundary; static types describe internal code. Ruff format/lint and Pyright are all gates.

## Verification

```powershell
uv sync --all-groups
uv run ruff format --check .
uv run ruff check .
uv run pyright
uv run pytest
uv run sellerflow
```

Call `GET http://127.0.0.1:8000/health/live` and inspect one JSON log. The supported console entry
point at M0 is `sellerflow` (also `uv run python -m sellerflow`).

## Checklist

- [ ] Lockfile and project metadata agree; package version has one source.
- [ ] New configuration has a safe default or fails clearly at startup.
- [ ] New behavior and failure paths have meaningful tests through a public seam.
- [ ] Error and log outputs were checked for accidental sensitive data.
- [ ] README or runbook commands were executed, or are explicitly marked unverified.
- [ ] No generated caches, `.env`, raw evidence, or IDE state are staged.
