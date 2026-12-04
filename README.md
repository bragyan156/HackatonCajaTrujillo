# CajaTrujillo

A data/ML platform monorepo: **data extraction, data cleaning, and machine learning** (training, a model registry, inference). It uses Clean/Hexagonal Architecture: all business logic lives in one shared Python `core` package, and thin apps (HTTP API, Celery worker, React web) sit on top of it.

## Architecture

```mermaid
flowchart LR
  Web["apps/web<br/>React + Vite"] -- "HTTP /api/v1 (JWT)" --> API["apps/api<br/>FastAPI (thin)"]
  Web -- "Auth only" --> SBAuth["Supabase Auth"]
  API --> Core["packages/core<br/>domain / application / infrastructure"]
  Worker["apps/worker<br/>Celery processors"] --> Core
  API -- "JobQueuePort" --> Redis[("Redis")]
  Redis --> Worker
  Core --> PG[("Supabase Postgres")]
  Core --> Storage[("Supabase Storage<br/>bucket datasets")]
```

See [docs/architecture.md](docs/architecture.md) for the layers, flows, and storage layout.

## Prerequisites

- Node >= 22 and pnpm 12 (`npm i -g pnpm`; the exact version is pinned in `package.json`)
- [uv](https://docs.astral.sh/uv/) (installs Python 3.12 and the Python workspace)
- Docker (Redis, and the Supabase containers)
- [Supabase CLI](https://supabase.com/docs/guides/local-development/cli/getting-started)

## Setup

```bash
pnpm i
uv sync
supabase start
pnpm dev   # api, worker and web
```

Before `pnpm dev`:

1. Copy the env file: `cp .env.example .env`, then paste the keys printed by `supabase status` into `.env`: `VITE_SUPABASE_ANON_KEY` (the web login), `SUPABASE_SERVICE_ROLE_KEY` (api and worker only, never the browser) and the JWT secret if shown. Evidence OCR (photos and documents) also needs the image-extraction gateway: `IMAGE_EXTRACTION_BASE_URL`, `IMAGE_EXTRACTION_API_KEY` and `IMAGE_EXTRACTION_MODEL`; leave them empty to disable it (see `.env.example`).
2. Generate a Fernet key for `CREDENTIALS_ENCRYPTION_KEY`:
   `uv run python -c "from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())"`
3. Apply the migrations and create the `datasets` bucket: `supabase db reset`.
4. Run the worker and Redis (jobs need them): `docker compose -f docker-compose.dev.yml up redis worker`.
5. Install the git hooks once: `pnpm exec lefthook install` (pnpm 12 blocks lefthook's install script, see `allowBuilds` in `pnpm-workspace.yaml`).

The web app (the CAUCE design, Spanish UI, login with a Supabase user) runs at <http://localhost:5173> and the API at <http://localhost:8000> (`/openapi.json`, `/health`). The role of the user (`admin`, `analyst`, `viewer`) selects the profile: admin sees the jefe views, analyst the asesor views, viewer is read-only. Which modules are real and which still use demo data: [docs/modulos-frontend.md](docs/modulos-frontend.md).

## Tasks

Run any of these from the repository root with `pnpm <task>` (or `pnpm turbo run <task>`). Every workspace, JS or Python, defines its own scripts, so turbo runs everything.

| Task               | What it does                                                       |
| ------------------ | ------------------------------------------------------------------ |
| `lint`             | ESLint (TS) and ruff + import-linter (Python)                      |
| `check-types`      | `tsc` (TS) and mypy strict (Python)                                |
| `test`             | Vitest and pytest unit tests (integration tests skip without a DB) |
| `test:integration` | Repository tests against local Supabase (needs `DATABASE_URL`)     |
| `test:e2e`         | Playwright (see "End-to-end tests")                                |
| `generate:api`     | Regenerate `packages/api-client` from the FastAPI OpenAPI schema   |
| `build`            | Production builds                                                  |

Acceptance gate: `pnpm turbo run lint check-types test build`.

## End-to-end tests

`pnpm test:e2e` runs Playwright against the web dev server (`E2E_BASE_URL`, default <http://localhost:5173>). Install the browser once with `pnpm exec playwright install chromium` inside `e2e/`. Every spec signs in through `/login`, so these variables are required:

| Variable | Used by |
| --- | --- |
| `E2E_EMAIL`, `E2E_PASSWORD` | admin user (jefe views); also the user of the happy path |
| `E2E_ANALYST_EMAIL`, `E2E_ANALYST_PASSWORD` | analyst user (asesor views) |

- `dashboard`, `modulos` and `tiempo` only read demo data and are safe against any Supabase project the web points at.
- `happy-path` creates datasets, jobs and models (CSV, cleaning, training, prediction). Run it only against the local stack (`supabase start`, api, worker, Redis, web pointing at local Supabase), never against a shared remote database.

## Repository layout

```
apps/api/        FastAPI, thin HTTP layer          (api/modules/<module>/{router,controller,schemas}.py)
apps/worker/     Celery app                        (worker/processors/<job>_processor.py)
apps/web/        React + Vite                      (src/features/<module>/...)
packages/core/   ALL business logic (Python)       (core/modules/<module>/{domain,application,infrastructure})
packages/api-client/  TS types generated from the OpenAPI schema
packages/ui/     shadcn/ui + Tailwind design system (not used by apps/web, which has its own CAUCE components)
packages/eslint-config/, packages/typescript-config/
supabase/        Supabase CLI project: config.toml, migrations/, seed.sql
e2e/             Playwright
notebooks/       exploration only; never imported by apps
docs/            architecture, module creation guide, runbooks
```

## Documentation

- [AGENTS.md](AGENTS.md): commands, conventions, and rules for contributors and coding agents
- [docs/architecture.md](docs/architecture.md)
- [docs/module-creation-guide.md](docs/module-creation-guide.md)
- [docs/contracts/risk-model-api.md](docs/contracts/risk-model-api.md): the API the external risk model must offer (set `RISK_MODEL_API_URL` to switch it on)
- [docs/runbooks/](docs/runbooks/)

## Docker

`docker-compose.dev.yml` provides Redis plus api and worker containers (Supabase runs through its CLI and is reached via `host.docker.internal`). `docker-compose.prod.yml` runs api, worker, web (nginx), and Redis against an external Supabase project.
