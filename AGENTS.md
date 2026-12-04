# AGENTS.md

Monorepo for a risk-monitoring platform (ML models run outside it): Turborepo + pnpm (JS) and a uv workspace (Python). Per-app conventions live next to the code:
`apps/api/AGENTS.md`, `apps/worker/AGENTS.md`, `apps/web/AGENTS.md`. New-module walkthrough: `docs/module-creation-guide.md`.

## Commands

```bash
pnpm i && uv sync                          # install everything
pnpm dev                                   # all apps (turbo, persistent)
pnpm turbo run lint check-types test build # the acceptance gate
pnpm test:integration                      # needs local Supabase (DATABASE_URL)
pnpm test:e2e                              # Playwright, needs the full LOCAL stack (see README, "End-to-end tests")
pnpm generate:api                          # regenerate packages/api-client from the OpenAPI schema
supabase start | supabase db reset         # local Supabase; apply all migrations
docker compose -f docker-compose.dev.yml up redis worker
```

Every Python app/package also has a `package.json` whose scripts call `uv run ...`, so turbo drives both languages. Use `uv run --package <core|api|worker> ...` for one-off Python commands.

## Layers and where things go

- `packages/core/src/core/modules/<module>/`: `domain/` (entities, value objects, errors), `application/` (`ports.py`, `services/`), `infrastructure/` (`mappers.py`, `persistence/sqlalchemy/`, `adapters/`), and `__init__.py` as the public barrel.
- `packages/core/src/core/container.py`: the composition root (manual wiring). `config.py`: the single typed config.
- `apps/api/src/api/modules/<module>/{router,controller,schemas}.py`: HTTP only. `deps.py` reads services from the container.
- `apps/worker/src/worker/processors/<job>_processor.py`: one processor per job; it calls a core service.
- `apps/web/src/features/<module>/{api,hooks,components,schemas,types.ts}`.
- `supabase/migrations/`: the only source of schema truth.

Naming mirror: the module name is identical everywhere, e.g. `core/modules/evidence` <-> `api/modules/evidence` <-> `web/src/features/evidence`.

## Rules (full table with enforcement: `docs/module-creation-guide.md`)

- `domain/` is pure Python (no FastAPI, SQLAlchemy, Supabase).
- `application/` depends only on `domain/` and its own `ports.py`; services take ports in `__init__`.
- Concrete libraries (SQLAlchemy, supabase-py, Celery) only in `infrastructure/` or the composition root.
- Forbidden imports: `domain/` or `application/` importing infrastructure libraries, and apps importing a module's `infrastructure/` internals. import-linter enforces this; `pnpm lint` fails on violations.
- `container.py` wires everything by hand. No DI framework.
- ORM models never leave a module; mappers convert ORM <-> domain.
- Controllers hold no logic: parse input, call one service, return `{ "data": ... }`. Errors are `{ "error": { "code", "message" } }`, mapped in ONE handler.
- Long-running work never runs in a request: enqueue via `JobQueuePort`, return `202` + `job_id`, the worker runs it, the web reads the result from the owning resource (for example `GET /evidence/{id}`).
- The web never imports Python; it uses `packages/api-client` types. Supabase in the browser is for Auth only.
- Secrets live only in `.env`; list every variable in `.env.example`. The service-role key never reaches the frontend.
- Worker processor files are named `<job>_processor.py` (not `<job>.processor.py`, which is not an importable module name).

## Testing conventions

- Core: unit tests per service with in-memory fakes of the ports; repository integration tests (marker `integration`, skipped unless `DATABASE_URL` is reachable).
- API: httpx `AsyncClient` per router, services replaced through the container.
- Worker: processor tests with Celery in eager mode.
- Web: Vitest + Testing Library + MSW. E2E: Playwright (`e2e/`).
- Change behavior test-first; assert every observable effect (body, status, persisted data).

## Process

- Conventional Commits. Never commit `.env`.
- Schema changes: `supabase migration new <name>`, never ORM auto-create. Run `supabase db reset` to verify.
- Changed an endpoint or schema? Run `pnpm generate:api` and commit `packages/api-client`.
