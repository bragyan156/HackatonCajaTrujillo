# Module creation guide

This guide follows the `evidence` module, the reference slice implemented in every layer, and ends with a checklist for adding a new module and the non-negotiable rules table. File names below are the canonical locations; open the `evidence` module to see the exact files (some layers split a file into several).

The module name is identical in every layer: `evidence` (or your `<module>`).

```
packages/core/src/core/modules/evidence/    business logic
apps/api/src/api/modules/evidence/          HTTP
packages/api-client/                       generated TS types
apps/web/src/features/evidence/             UI
supabase/migrations/                       schema
```

## 1. Core domain

`packages/core/src/core/modules/evidence/domain/`

- `entities.py`: `Evidence` (kind, status, storage path, extracted data, review state).
- `value_objects.py`: `EvidencePath`, `ImageFile`, `ExtractedData`, kind and status enums.
- `errors.py`: module errors that subclass the shared domain errors from `core/shared/domain/errors.py` (`NotFoundError`, `ConflictError`, `ValidationError`, `ForbiddenError`, `UnauthorizedError`).
- Pure functions such as the summary of confirmed documents (`services.py`) live here too.

Pure Python only: no FastAPI, SQLAlchemy, or Supabase.

## 2. Application: ports and services

`packages/core/src/core/modules/evidence/application/`

- `ports.py`: Protocols the services need, for example an evidence repository, an image data extractor, and the shared storage and job-queue ports.
- `services/`: one class per use case (request upload URL, register photo or document, extract, correct, confirm, list, summary). Services receive ports in `__init__` and import only `domain/` and `ports.py`.

## 3. Infrastructure

`packages/core/src/core/modules/evidence/infrastructure/`

- `persistence/sqlalchemy/`: ORM models and repository implementations (async SQLAlchemy). ORM models stay private to the module.
- `mappers.py`: ORM <-> domain entity conversion.
- `adapters/`: the image data extractors (Claude, OpenAI-compatible) and, in the shared code, the Supabase Storage adapter (shared storage code lives in `core/shared/infrastructure/{db,storage,supabase}`).

## 4. Container wiring

`packages/core/src/core/container.py` builds every repository, adapter, and service by hand and exposes the services. Add your module's wiring here; there is no DI framework, so the wiring is the documentation. The module's `__init__.py` barrel exports only the public API (services, entities, errors, ports), never ORM models.

## 5. API layer

`apps/api/src/api/modules/evidence/`

- `schemas.py`: Pydantic request/response models (the DTOs of the HTTP contract).
- `controller.py`: parse input, call one service, return `{ "data": ... }`. No business logic.
- `router.py`: routes under `/api/v1/evidence`, using `Depends(...)` functions from `apps/api/src/api/deps.py` that read services from the container.
- Register the router in `apps/api/src/api/main.py`. Domain errors need no code here: the single exception handler maps them to status codes.

## 6. Regenerate the API client

```bash
pnpm generate:api
```

This exports the OpenAPI schema without running a server and regenerates `packages/api-client` (`openapi.json`, `src/schema.ts`). Commit the generated files; CI fails if they drift. See [runbooks/regenerate-api-client.md](runbooks/regenerate-api-client.md).

## 7. Web feature

`apps/web/src/features/evidence/`

- `api/`: fetchers that use the typed client from `@repo/api-client`.
- `hooks/`: TanStack Query hooks with query-key factories.
- `components/`: container components (data) and presentational components (UI, from `@repo/ui`).
- `schemas/`: Zod schemas for forms (react-hook-form).
- `types.ts`: re-exports and narrowing of generated types.
- Register screens in `apps/web/src/routes`. The web never imports Python and uses Supabase only for Auth.

## 8. Tests at each layer

| Layer          | Test                                                                                                       |
| -------------- | ---------------------------------------------------------------------------------------------------------- |
| Domain         | Plain unit tests (entities, pure functions)                                                                 |
| Application    | Service unit tests with in-memory fakes of the ports                                                       |
| Infrastructure | Repository integration tests against local Supabase (marker `integration`; skipped without `DATABASE_URL`) |
| API            | httpx `AsyncClient` per router, services replaced through the container                                    |
| Worker         | Processor tests with Celery in eager mode (for job-based modules)                                          |
| Web            | Vitest + Testing Library + MSW                                                                             |
| E2E            | Playwright specs against the web app                                            |

## 9. SQL migration

```bash
supabase migration new create_evidence
```

Write the tables (UUID PKs, `created_at`/`updated_at`), enable RLS, add policies, then run `supabase db reset` to verify. Never use ORM auto-create. See [runbooks/migrations.md](runbooks/migrations.md).

## Long-running work

If the module needs a job (for example the evidence `image_extraction`): the service enqueues through `JobQueuePort` and the controller returns `202`; add a processor `apps/worker/src/worker/processors/<job>_processor.py` that calls the core service; the web reads the status from the module's own resource.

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
| `domain/` is pure Python: no FastAPI, SQLAlchemy, or Supabase imports.                                                                                             | Business rules stay testable and independent of frameworks.                        | import-linter contracts (`pnpm lint`), code review.                                                 |
| `application/` depends only on `domain/` and its own `ports.py`; services receive ports through `__init__`.                                                                         | Use cases depend on abstractions, so adapters are swappable and fakes are trivial. | import-linter layer contract, code review, service unit tests built from in-memory fakes.           |
| Concrete libraries (SQLAlchemy, supabase-py, Celery) appear only in `infrastructure/` or the composition root.                                                     | Library choices stay replaceable and contained.                                    | import-linter forbidden-import contracts, code review.                                              |
| `container.py` builds every repository, adapter, and service by hand; no DI framework.                                                                                              | Every wire can be traced by reading one file.                                      | Code review; no DI dependency in `pyproject.toml`; container used in API and worker tests.          |
| ORM models are never exported from a module; mappers convert ORM <-> domain entities.                                                                                               | Persistence shape does not leak into the domain or other modules.                  | Barrel `__init__.py` review, import-linter (apps cannot import `infrastructure`), repository tests. |
| Controllers in `apps/api` hold no business logic: parse input, call one service, return `{ "data": ... }`.                                                                          | Logic stays reusable by the worker and testable without HTTP.                      | Code review; router tests with services replaced through the container.                             |
| Domain errors are mapped to HTTP status codes in ONE exception handler. Error body: `{ "error": { "code": "...", "message": "..." } }`.                                             | A uniform, predictable error contract.                                             | API tests asserting status and body for each error type.                                            |
| Long-running work NEVER runs in the request: enqueue through `JobQueuePort`, return `202`; the worker processor calls the core service; the frontend reads the status from the owning resource. | Requests stay fast and work survives restarts; the queue backend stays swappable.  | Code review; API tests asserting `202`; worker tests in eager mode.                      |
| The frontend NEVER imports Python code; it uses types from `packages/api-client`, regenerated with `turbo run generate:api`.                                                        | One typed contract between backend and frontend.                                   | CI drift check (`git diff --exit-code packages/api-client`), type-check, code review.               |
| The frontend uses Supabase only for Auth; all data and file access goes through FastAPI; uploads use signed upload URLs issued by the API.                                          | Authorization and validation live in one place.                                    | Code review; web tests (MSW mocks the API); e2e.                                                    |
| Secrets live only in `.env` (never committed); `.env.example` lists every variable; the service-role key is used only by api/worker, never by the frontend.                         | Prevent credential leaks and privilege escalation from the browser.                | `.gitignore`, only `VITE_*` variables are bundled into the web app, code review.                    |
