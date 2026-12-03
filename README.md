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
pnpm dev
```

Before `pnpm dev`:

1. Copy the env file: `cp .env.example .env`, then paste the keys printed by `supabase status` (anon key, service role key, JWT secret if shown) into `.env`.
2. Generate a Fernet key for `CREDENTIALS_ENCRYPTION_KEY`:
   `uv run python -c "from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())"`
3. Apply the migrations and create the `datasets` bucket: `supabase db reset`.
4. Run the worker and Redis (jobs need them): `docker compose -f docker-compose.dev.yml up redis worker`.
5. Install the git hooks once: `pnpm exec lefthook install` (pnpm 12 blocks lefthook's install script, see `allowBuilds` in `pnpm-workspace.yaml`).

The web app runs at <http://localhost:5173> and the API at <http://localhost:8000> (`/openapi.json`, `/health`).

## Tasks

Run any of these from the repository root with `pnpm <task>` (or `pnpm turbo run <task>`). Every workspace, JS or Python, defines its own scripts, so turbo runs everything.

| Task               | What it does                                                       |
| ------------------ | ------------------------------------------------------------------ |
| `lint`             | ESLint (TS) and ruff + import-linter (Python)                      |
| `check-types`      | `tsc` (TS) and mypy strict (Python)                                |
| `test`             | Vitest and pytest unit tests (integration tests skip without a DB) |
| `test:integration` | Repository tests against local Supabase (needs `DATABASE_URL`)     |
| `test:e2e`         | Playwright happy path (needs the full local stack)                 |
| `generate:api`     | Regenerate `packages/api-client` from the FastAPI OpenAPI schema   |
| `build`            | Production builds                                                  |

Acceptance gate: `pnpm turbo run lint check-types test build`.

## Repository layout

```
apps/api/        FastAPI, thin HTTP layer          (api/modules/<module>/{router,controller,schemas}.py)
apps/worker/     Celery app                        (worker/processors/<job>_processor.py)
apps/web/        React + Vite                      (src/features/<module>/...)
packages/core/   ALL business logic (Python)       (core/modules/<module>/{domain,application,infrastructure})
packages/api-client/  TS types generated from the OpenAPI schema
packages/ui/     shadcn/ui + Tailwind design system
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
- [docs/runbooks/](docs/runbooks/)

## Docker

`docker-compose.dev.yml` provides Redis plus api and worker containers (Supabase runs through its CLI and is reached via `host.docker.internal`). `docker-compose.prod.yml` runs api, worker, web (nginx), and Redis against an external Supabase project.
