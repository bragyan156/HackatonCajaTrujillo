# Module creation guide

This guide follows the `dataset` module, the reference slice implemented in every layer, and ends with a checklist for adding a new module and the non-negotiable rules table. File names below are the canonical locations; open the `dataset` module to see the exact files (some layers split a file into several).

The module name is identical in every layer: `dataset` (or your `<module>`).

```
packages/core/src/core/modules/dataset/    business logic
apps/api/src/api/modules/dataset/          HTTP
packages/api-client/                       generated TS types
apps/web/src/features/dataset/             UI
supabase/migrations/                       schema
```

## 1. Core domain

`packages/core/src/core/modules/dataset/domain/`

- `entities.py`: `Dataset` and the immutable `DatasetVersion` (stage `raw` -> `cleaned` -> `features`, schema snapshot, row count, checksum, storage path).
- `value_objects.py`: `ColumnSchema`, `SchemaSnapshot`, stage enum.
- `errors.py`: module errors that subclass the shared domain errors from `core/shared/domain/errors.py` (`NotFoundError`, `ConflictError`, `ValidationError`, `ForbiddenError`, `UnauthorizedError`).
- Pure functions such as the version diff (added, removed, and changed columns, row count delta) live here too.

Pure Python only: no FastAPI, SQLAlchemy, Supabase, polars, or sklearn.

## 2. Application: ports and services

`packages/core/src/core/modules/dataset/application/`

- `ports.py`: Protocols the services need, for example a dataset repository, a dataset version repository, a storage port (signed upload URL, read, write), and a tabular port (CSV -> parquet, schema, row count, preview).
- `services/`: one class per use case (create dataset, list, get detail, create upload URL, ingest version, preview, diff). Services receive ports in `__init__` and import only `domain/` and `ports.py`.

## 3. Infrastructure

`packages/core/src/core/modules/dataset/infrastructure/`

- `persistence/sqlalchemy/`: ORM models and repository implementations (async SQLAlchemy). ORM models stay private to the module.
- `mappers.py`: ORM <-> domain entity conversion.
- `adapters/`: the polars tabular adapter and the Supabase Storage adapter (shared storage code lives in `core/shared/infrastructure/{db,storage,supabase}`).

## 4. Container wiring

`packages/core/src/core/container.py` builds every repository, adapter, and service by hand and exposes the services. Add your module's wiring here; there is no DI framework, so the wiring is the documentation. The module's `__init__.py` barrel exports only the public API (services, entities, errors, ports), never ORM models.

## 5. API layer

`apps/api/src/api/modules/dataset/`

- `schemas.py`: Pydantic request/response models (the DTOs of the HTTP contract).
- `controller.py`: parse input, call one service, return `{ "data": ... }`. No business logic.
- `router.py`: routes under `/api/v1/datasets`, using `Depends(...)` functions from `apps/api/src/api/deps.py` that read services from the container.
- Register the router in `apps/api/src/api/main.py`. Domain errors need no code here: the single exception handler maps them to status codes.

## 6. Regenerate the API client

```bash
pnpm generate:api
```

This exports the OpenAPI schema without running a server and regenerates `packages/api-client` (`openapi.json`, `src/schema.ts`). Commit the generated files; CI fails if they drift. See [runbooks/regenerate-api-client.md](runbooks/regenerate-api-client.md).

## 7. Web feature

`apps/web/src/features/dataset/`

- `api/`: fetchers that use the typed client from `@repo/api-client`.
- `hooks/`: TanStack Query hooks with query-key factories.
- `components/`: container components (data) and presentational components (UI, from `@repo/ui`).
- `schemas/`: Zod schemas for forms (react-hook-form).
- `types.ts`: re-exports and narrowing of generated types.
- Register screens in `apps/web/src/routes`. The web never imports Python and uses Supabase only for Auth.

## 8. Tests at each layer

| Layer          | Test                                                                                                       |
| -------------- | ---------------------------------------------------------------------------------------------------------- |
| Domain         | Plain unit tests (entities, diff function)                                                                 |
| Application    | Service unit tests with in-memory fakes of the ports                                                       |
| Infrastructure | Repository integration tests against local Supabase (marker `integration`; skipped without `DATABASE_URL`) |
| API            | httpx `AsyncClient` per router, services replaced through the container                                    |
| Worker         | Processor tests with Celery in eager mode (for job-based modules)                                          |
| Web            | Vitest + Testing Library + MSW                                                                             |
| E2E            | Playwright happy path (upload CSV -> clean -> train -> predict)                                            |

## 9. SQL migration

```bash
supabase migration new create_datasets
```

Write the tables (UUID PKs, `created_at`/`updated_at`), enable RLS, add policies, then run `supabase db reset` to verify. Never use ORM auto-create. See [runbooks/migrations.md](runbooks/migrations.md).

## Long-running work

If the module needs a job (extraction, cleaning, training, batch inference): the controller enqueues through `JobQueuePort` and returns `202` + `job_id`; add a processor `apps/worker/src/worker/processors/<job>_processor.py` that calls the core service; the web polls `/api/v1/jobs/{id}`.

## Checklist: adding a new module

1. [ ] Pick a name; use it identically in core, api, and web.
2. [ ] Core `domain/`: entities, value objects, errors (pure Python).
3. [ ] Core `application/ports.py` and `services/` (ports via `__init__`).
4. [ ] Core `infrastructure/`: ORM models, mappers, repositories, adapters.
5. [ ] Module `__init__.py` barrel (no ORM models exported).
6. [ ] Wire it by hand in `container.py`.
7. [ ] SQL migration with RLS enabled (`supabase migration new`), verify with `supabase db reset`.
8. [ ] API `schemas.py`, `controller.py`, `router.py`; add a dependency in `deps.py`; register the router in `main.py`.
9. [ ] Long-running work: `JobQueuePort` + worker processor + `202` response.
10. [ ] `pnpm generate:api` and commit `packages/api-client`.
11. [ ] Web feature folder: `api/`, `hooks/`, `components/`, `schemas/`, `types.ts`; route and screen.
12. [ ] Tests at every layer (see section 8).
13. [ ] New environment variables added to `.env.example`.
14. [ ] `pnpm turbo run lint check-types test build` passes.

## Non-negotiable rules

| Rule                                                                                                                                                                                | Why                                                                                | How it is enforced                                                                                  |
| ----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | ---------------------------------------------------------------------------------- | --------------------------------------------------------------------------------------------------- |
| `domain/` is pure Python: no FastAPI, SQLAlchemy, Supabase, polars, or sklearn imports.                                                                                             | Business rules stay testable and independent of frameworks.                        | import-linter contracts (`pnpm lint`), code review.                                                 |
| `application/` depends only on `domain/` and its own `ports.py`; services receive ports through `__init__`.                                                                         | Use cases depend on abstractions, so adapters are swappable and fakes are trivial. | import-linter layer contract, code review, service unit tests built from in-memory fakes.           |
| Concrete libraries (SQLAlchemy, supabase-py, polars, sklearn, Celery) appear only in `infrastructure/` or the composition root.                                                     | Library choices stay replaceable and contained.                                    | import-linter forbidden-import contracts, code review.                                              |
| `container.py` builds every repository, adapter, and service by hand; no DI framework.                                                                                              | Every wire can be traced by reading one file.                                      | Code review; no DI dependency in `pyproject.toml`; container used in API and worker tests.          |
| ORM models are never exported from a module; mappers convert ORM <-> domain entities.                                                                                               | Persistence shape does not leak into the domain or other modules.                  | Barrel `__init__.py` review, import-linter (apps cannot import `infrastructure`), repository tests. |
| Controllers in `apps/api` hold no business logic: parse input, call one service, return `{ "data": ... }`.                                                                          | Logic stays reusable by the worker and testable without HTTP.                      | Code review; router tests with services replaced through the container.                             |
| Domain errors are mapped to HTTP status codes in ONE exception handler. Error body: `{ "error": { "code": "...", "message": "..." } }`.                                             | A uniform, predictable error contract.                                             | API tests asserting status and body for each error type.                                            |
| Long-running work NEVER runs in the request: enqueue through `JobQueuePort`, return `202` + `job_id`; the worker processor calls the core service; the frontend polls `/jobs/{id}`. | Requests stay fast and work survives restarts; the queue backend stays swappable.  | Code review; API tests asserting `202` + `job_id`; worker tests in eager mode.                      |
| The frontend NEVER imports Python code; it uses types from `packages/api-client`, regenerated with `turbo run generate:api`.                                                        | One typed contract between backend and frontend.                                   | CI drift check (`git diff --exit-code packages/api-client`), type-check, code review.               |
| The frontend uses Supabase only for Auth; all data and file access goes through FastAPI; uploads use signed upload URLs issued by the API.                                          | Authorization and validation live in one place.                                    | Code review; web tests (MSW mocks the API); e2e.                                                    |
| Secrets live only in `.env` (never committed); `.env.example` lists every variable; the service-role key is used only by api/worker, never by the frontend.                         | Prevent credential leaks and privilege escalation from the browser.                | `.gitignore`, only `VITE_*` variables are bundled into the web app, code review.                    |
