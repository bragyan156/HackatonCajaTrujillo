# Feature: monorepo-scaffold

Objective: scaffold the data/ML monorepo (Turborepo + pnpm + uv, FastAPI hexagonal core, Celery worker, React web, Supabase). The `dataset` module is the end-to-end reference slice, and the extraction -> cleaning -> training flow is stubbed through the worker.
Branch: `feat/monorepo-scaffold`. Delivery: `ask-on-risk`. Test runners: pytest (+pytest-asyncio) for Python, Vitest for web, Playwright for e2e, all through `pnpm turbo run ...`.

## Specs

Quoted fragments are verbatim from the request (L1). Lines marked **Assumption** are decisions the parent made where the request offered a choice or was silent.

- **S1 Layout and stack.** Follow the "Repository layout" tree in L1 exactly. Stack: "Monorepo: Turborepo + pnpm workspaces (JS) and a uv workspace (Python). Every Python app/package also has a `package.json` whose scripts call `uv run ...`, so `turbo run dev|lint|test|check-types|build` runs everything." "Backend: Python 3.12, FastAPI, Pydantic v2, SQLAlchemy 2 (async, asyncpg)." "Worker: Celery + Redis, placed behind a `JobQueuePort` so it can be swapped later (e.g. Supabase pgmq)." "Data/ML: polars (or pandas), pandera for data contracts, scikit-learn (extensible to other trainers), joblib/ONNX for model artifacts." "Frontend: React 19 + Vite + TypeScript, React Router (or TanStack Router), TanStack Query, Zustand, react-hook-form + Zod, Tailwind 4 + shadcn/ui, Supabase JS client (auth only)." "Quality: ruff, mypy (strict) or pyright, pytest + pytest-asyncio; ESLint, Prettier, Vitest, Testing Library, MSW; Playwright for e2e; lefthook or husky + lint-staged."
  - **Assumption** choices: polars, React Router (`react-router` library, data router), mypy strict, lefthook, import-linter for layer rules, joblib for artifacts.
  - **Assumption** versions (latest as of 2026-12-03, checked on the registries): pnpm 12.26.0 (`packageManager`), turbo 2.11, **typescript 6.0.x** (typescript-eslint 8.74 needs `typescript >=4.8.4 <6.1.0`, so not TS 7), vite 8, react 19.3, react-router 8, @tanstack/react-query 5, zustand 5, react-hook-form 7, zod 4, tailwindcss 4.3, @supabase/supabase-js 2, eslint 10, prettier 3, vitest 5, msw 3, @playwright/test 1.65, openapi-typescript 7, openapi-fetch 0.17. Python: fastapi 0.165, pydantic 2.14, pydantic-settings 2.16, sqlalchemy 2.1, asyncpg 0.32, celery 5.7, redis 8, polars 2.2, pandera 0.36, scikit-learn 1.9, joblib 1.6, supabase 2.34, pyjwt 2.15 (+cryptography), ruff 0.17, mypy 2.4, pytest 9, pytest-asyncio 1.5, import-linter 2.17, httpx 0.29, uvicorn 0.55. If a version combination fails to install or run, pin the newest working one and note why.
  - **Assumption** workspace names: `@repo/core`, `@repo/api`, `@repo/worker`, `@repo/web`, `@repo/ui`, `@repo/api-client`, `@repo/eslint-config`, `@repo/typescript-config`. Python import packages are `core`, `api`, `worker` (src layout).
- **S2 Core architecture.** "All business logic lives in one shared `core` package, split into modules." "Each module has three layers: domain / application (ports + services) / infrastructure (adapters)." "Dependencies are wired by hand in one composition root; no DI framework." "Every module has a mirror in each layer, with the same name everywhere: `packages/core/.../<module>` <-> `apps/api/.../<module>` <-> `apps/web/src/features/<module>`."
- **S3 Non-negotiable rules** (verbatim):
  - "`domain/` is pure Python: no FastAPI, SQLAlchemy, Supabase, polars, or sklearn imports."
  - "`application/` depends only on `domain/` and its own `ports.py` (Protocols/ABCs). Services receive ports through `__init__`."
  - "Concrete libraries (SQLAlchemy, supabase-py, polars, sklearn, Celery) appear only in `infrastructure/` or the composition root."
  - "`container.py` builds every repository, adapter, and service by hand. No DI framework, so every wire can be traced."
  - "ORM models are never exported from a module; mappers convert ORM <-> domain entities."
  - "Controllers in `apps/api` hold no business logic: parse input, call one service, return `{ "data": ... }`."
  - "Domain errors (`NotFoundError`, `ConflictError`, `ValidationError`, `ForbiddenError`, `UnauthorizedError`) are mapped to HTTP status codes in ONE exception handler. Error body: `{ "error": { "code": "...", "message": "..." } }`."
  - "Long-running work (extraction, cleaning, training, batch inference) NEVER runs in the request: the API enqueues a job through `JobQueuePort` and returns `202` + `job_id`; the worker processor calls the core service. The frontend polls `/jobs/{id}` (or later subscribes through Supabase Realtime)."
  - "The frontend NEVER imports Python code; it uses types from `packages/api-client` (regenerated from `/openapi.json` with a `turbo run generate:api` task)."
  - "The frontend uses Supabase only for Auth. All data and file access goes through FastAPI. File uploads use signed upload URLs issued by the API."
  - "Secrets live only in `.env` (never committed); `.env.example` lists every variable. The service-role key is used only by the api/worker, never by the frontend."
- **S4 Core modules.** One vertical slice each, as listed in L1 "Core modules": `source`, `extraction`, `cleaning`, `dataset`, `training`, `model_registry`, `inference`, `job`, `auth`/`user`. Verbatim key points: `source` "Port: `SourceConnectorPort` with one adapter per source type", "credentials encrypted at rest"; `extraction` "stores it in the bucket at `raw/{dataset_id}/{run_id}.parquet`. Tracks status, row counts, and errors."; `dataset` "dataset metadata and **immutable versions** (raw -> cleaned -> features), each with a schema snapshot, row count, checksum, and storage path."; `cleaning` "an ordered list of steps (dedupe, null strategy, type casting, outlier rules, normalization). Port: `CleaningStepPort`. A data contract (pandera) is checked after cleaning and writes a quality report."; `training` "dataset version + algorithm + hyperparameters -> trained model + metrics. Port: `ModelTrainerPort` (sklearn adapter first)."; `model_registry` "stage (`staging`/`production`/`archived`), and the artifact path `models/{model_id}/{version}/model.joblib` in the bucket. Port: `ModelArtifactStoragePort`."; `inference` "Model loading is cached and swapped when a new version is promoted."; `job` "generic job tracking (queued/running/succeeded/failed, progress, logs), shared by extraction, cleaning, and training."; `auth`/`user` "an adapter that verifies Supabase Auth JWTs, plus roles/permissions (`admin`, `analyst`, `viewer`)." Non-goals keep "`ModelRegistryPort` so it can be added later".
- **S5 HTTP layer.** "The HTTP layer is thin: controllers have no logic, every response is `{ "data": ... }`, and one error handler maps domain errors to HTTP status codes." `apps/api/src/api/{main.py, deps.py, middleware/ (auth (Supabase JWT/JWKS), request logging, CORS, rate limit), modules/<module>/{router.py, controller.py, schemas.py}}`. API contract: see **Contract C1** below.
- **S6 Worker.** "Background jobs run in a separate worker app with one processor per job, and processors call core services." `apps/worker/src/worker/{celery_app.py, processors/<job>.processor.py, schedules.py}`.
  - **Assumption**: the files are named `processors/<job>_processor.py` because `extraction.processor.py` is not an importable Python module name. The docs record this deviation.
- **S7 Supabase.** "The Supabase CLI owns the schema: SQL migrations in `supabase/migrations/` are the source of truth (no ORM auto-create). Local dev uses `supabase start`." "One migration creates the private bucket `datasets` (`insert into storage.buckets ...`) and storage policies. Bucket prefixes: `raw/`, `clean/`, `features/`, `models/`, `reports/`." "RLS is enabled on every table. The API connects with the service role and enforces authorization in the application layer. Policies still protect direct access." "Tables (minimum): sources, extraction_runs, datasets, dataset_versions, cleaning_pipelines, cleaning_runs, training_jobs, models, model_versions, predictions_batches, jobs, user_roles. Use UUID PKs and `created_at`/`updated_at` timestamps."
- **S8 Frontend.** "One feature folder per core module: `api/` (fetchers that use the typed client), `hooks/` (TanStack Query hooks with query-key factories), `components/`, `schemas/` (Zod for forms), `types.ts` (re-exports/narrowing from `api-client`)." "Use the container/presentational pattern; design-system components come from `packages/ui`." "Screens: login, sources, extraction runs, dataset explorer (version diff + quality report), cleaning pipeline builder, training jobs, model registry (promote/archive), inference playground, and a jobs monitor."
- **S9 Testing & tooling.** "Core: unit tests per service using in-memory fakes of the ports, plus integration tests for the SQLAlchemy repos against local Supabase." "API: httpx `AsyncClient` tests per router, with the services replaced through the container." "Worker: processor tests with Celery in eager mode." "Web: Vitest + Testing Library + MSW. Playwright e2e for the happy path (upload CSV -> clean -> train -> predict)." "CI: lint, type-check, test, and build for Python and TS through turbo, plus the Supabase migrations check." "Docker: Dockerfiles for api, worker, and web; `docker-compose.dev.yml` with Redis (Supabase runs through its CLI)."
  - **Assumption**: integration tests use the pytest marker `integration` and are skipped unless `DATABASE_URL` reaches a live database, so the default `test` task passes from a clean clone. Playwright runs under its own `test:e2e` turbo task, which is outside `test`.
- **S10 Deliverables.** "1. The full scaffold above, with ONE complete reference module (`dataset`) implemented end to end in every layer (core -> container -> api router -> web feature) plus its tests." "2. The `extraction` -> `cleaning` -> `training` flow wired with stubs that run through the worker." "3. `docs/module-creation-guide.md`: a step-by-step tour of how a module flows through every layer, a checklist for adding a new module, and the non-negotiable rules table." "4. A root `AGENTS.md` and one `AGENTS.md` per app with commands and conventions." "5. `README.md` with setup: `pnpm i`, `uv sync`, `supabase start`, `pnpm dev`."
- **S11 Acceptance.** "`pnpm turbo run lint check-types test build` passes from a clean clone." "`supabase db reset` applies every migration and creates the `datasets` bucket." "Uploading a CSV through the web app creates a dataset version stored in the bucket, and the API returns `{ "data": ... }`." "No `domain/` or `application/` file imports infrastructure libraries (enforce with import-linter or a ruff rule)."
- **S12 Non-goals.** "Multi-tenancy, feature store, distributed training, MLflow integration (keep `ModelRegistryPort` so it can be added later)."

### Contract C1 — HTTP API (shared by backend, web, MSW mocks, e2e)

Base prefix `/api/v1`, except `GET /health` and `GET /openapi.json`. Every route except `/health` requires `Authorization: Bearer <Supabase access token>`. Success body `{ "data": <payload> }`. Error body `{ "error": { "code": "<snake_case>", "message": "..." } }`. Status mapping: ValidationError 422, UnauthorizedError 401, ForbiddenError 403, NotFoundError 404, ConflictError 409, unhandled 500 (`internal_error`). Request validation errors (FastAPI) also use the error body (code `validation_error`, 422). JSON uses snake_case and ISO-8601 timestamps; ids are UUID strings.

DTOs:
- `ColumnSchema {name: str, dtype: str, nullable: bool}`; `SchemaSnapshot {columns: ColumnSchema[]}`
- `DatasetOut {id, name, description: str|null, created_by: uuid|null, latest_version: int|null, created_at, updated_at}`
- `DatasetVersionOut {id, dataset_id, version: int (1-based, per dataset), stage: "raw"|"cleaned"|"features", parent_version_id: uuid|null, schema_snapshot: SchemaSnapshot, row_count: int, checksum: str (sha256 hex of the stored parquet bytes), storage_path: str, quality_report: object|null, created_at}`
- `DatasetDetailOut = DatasetOut + {versions: DatasetVersionOut[]}` (versions ordered by `version` desc)
- `UploadUrlOut {path: str, signed_url: str, token: str}`
- `VersionDiffOut {from_version_id, to_version_id, added_columns: ColumnSchema[], removed_columns: ColumnSchema[], changed_columns: {name, from_dtype, to_dtype}[], row_count_delta: int}`
- `VersionPreviewOut {columns: str[], rows: object[]}`
- `JobOut {id, type: "extraction"|"cleaning"|"training"|"batch_inference", status: "queued"|"running"|"succeeded"|"failed", progress: int 0-100, logs: str[], error: str|null, payload: object, result: object|null, created_by: uuid|null, created_at, updated_at}`
- `JobAcceptedOut {job_id: uuid}` returned with HTTP 202
- `MeOut {id, email: str|null, role: "admin"|"analyst"|"viewer"}`

Endpoints for the reference slice (T2, fully implemented):
- `GET /health` -> `{data: {status: "ok"}}`
- `GET /api/v1/me` -> `MeOut`
- `GET /api/v1/datasets` -> `DatasetOut[]`
- `POST /api/v1/datasets` `{name, description?}` -> 201 `DatasetOut` (duplicate name -> 409 `conflict`; requires role analyst|admin)
- `GET /api/v1/datasets/{dataset_id}` -> `DatasetDetailOut`
- `GET /api/v1/datasets/{dataset_id}/versions` -> `DatasetVersionOut[]`
- `POST /api/v1/datasets/{dataset_id}/uploads` `{filename, content_type}` -> 201 `UploadUrlOut`. Only `.csv` is accepted (else 422). Upload path: `raw/{dataset_id}/uploads/{upload_id}.csv`.
- `POST /api/v1/datasets/{dataset_id}/versions` `{storage_path}` -> 201 `DatasetVersionOut`. Reads the uploaded CSV through the storage port, converts it to parquet through a tabular port (polars adapter), and stores `raw/{dataset_id}/{version_id}.parquet`. It records the schema snapshot, row count and sha256 checksum as a new immutable raw version. **Assumption**: this runs synchronously in the request because it is one upload's ingestion, not a long-running job. Larger sources go through `extraction`.
- `GET /api/v1/datasets/{dataset_id}/versions/{version_id}/preview?limit=50` -> `VersionPreviewOut` (limit 1..500)
- `GET /api/v1/datasets/{dataset_id}/versions/diff?from_version_id=..&to_version_id=..` -> `VersionDiffOut` (pure domain function)
- `GET /api/v1/jobs?type=&status=` -> `JobOut[]`; `GET /api/v1/jobs/{job_id}` -> `JobOut`

Endpoints for the flow and the other modules (T5, stubs allowed but wired through the worker):
- `GET/POST /api/v1/sources` (`{name, type: "api"|"file"|"database"|"scraping", config: object, credentials?: object}`, credentials Fernet-encrypted, never returned) -> `SourceOut {id, name, type, config, has_credentials, created_at, updated_at}`
- `GET /api/v1/extractions` -> `ExtractionRunOut[]`; `POST /api/v1/extractions` `{source_id, dataset_id}` -> 202 `JobAcceptedOut`
- `GET/POST /api/v1/cleaning/pipelines` (`{name, dataset_id, steps: {type: "dedupe"|"null_strategy"|"cast"|"outlier"|"normalize", params: object}[]}`) -> `CleaningPipelineOut`; `POST /api/v1/cleaning/runs` `{pipeline_id, dataset_version_id}` -> 202 `JobAcceptedOut`
- `GET /api/v1/training/jobs` -> `TrainingJobOut[]`; `POST /api/v1/training/jobs` `{dataset_version_id, target_column, algorithm: "random_forest"|"logistic_regression"|"linear_regression", hyperparameters: object}` -> 202 `JobAcceptedOut`
- `GET /api/v1/models` -> `ModelOut[]` (with versions); `POST /api/v1/models/{model_id}/versions/{version}/promote` and `.../archive` -> `ModelVersionOut`
- `POST /api/v1/inference/predict` `{model_id, rows: object[]}` -> `{predictions: any[], model_version: int}` (online, uses the cached production model); `POST /api/v1/inference/batch` `{model_id, dataset_version_id}` -> 202 `JobAcceptedOut`

### Contract C2 — environment variables

`.env.example` at the repository root is the single list, owned by the parent. Writers report any variable they need and must not edit the file. The web app reads only `VITE_*` (vite `envDir` points to the repository root).

### Contract C3 — workspace and tasks

Root `package.json`, `pnpm-workspace.yaml`, `turbo.json`, `.prettierrc`, `.gitignore` and `.env.example` are created by the parent in T1. Turbo tasks: `build`, `lint`, `check-types`, `test`, `dev` (persistent), `generate:api`, `test:e2e`, `test:integration`. Every workspace (JS or Python) defines `lint`, `check-types`, `test`, `build` (a Python app may use `uv build` or a byte-compile check), and apps also define `dev`. `@repo/api-client` `generate:api` runs `uv run --package api python -m api.openapi_export <path>` (no running server), then `openapi-typescript`. The generated `openapi.json` and `src/schema.ts` are committed so a clean clone builds without Python.

## Tasks

| ID | Specs | Route | Status | Evidence |
|----|-------|-------|--------|----------|
| T1 | S1, S3, C2, C3 | inline (parent) | done | 9d81fcb |
| T2 | S1-S7, S9, S11, C1 (reference + job + auth) | delegated writer `backend` — trigger: parallel units T2/T3/T4 launched together, disjoint surfaces | done; verifier (item 2): no blockers, 19/20 probes (N1 fixed in T5) | be9d152 — core 56 unit + 2 integration (PG17 w/ stubs), api 21 tests, mypy strict, lint-imports 2 contracts, violation proof |
| T3 | S1, S2, S3, S8, S9, S10.4 (web AGENTS), C1 | delegated writer `web` — same parallel trigger | done | c01c936 — turbo 15/15 (web 8, ui 3, api-client 2 tests), playwright --list ok |
| T4 | S9 (docker, CI), S10.3-5, S11 | delegated writer `infra-docs` — same parallel trigger | done | 8190677 — compose config -q ok (dev/prod), YAML parse ok, prettier ok; images not built |
| T5 | S4, S6, S9, S10.2, C1 (flow + other modules) | continuation of writer `backend` (depends on T2) | done | 7b4a5cb — core 102, api 35, worker 5 tests; mypy strict; lint-imports + sklearn violation proof; 3 integration tests on PG17 stub; N1/N3 fixes + verifier probes |
| T6 | S11 seam: install, regenerate api-client, full turbo run, fixes | inline (parent) | done | a8074ac, af735aa — clean clone: `pnpm install --frozen-lockfile`, `uv sync --frozen`, `pnpm turbo run lint check-types test build` 27/27; `generate:api` no drift |

## Log

- L1 (2026-12-03, user request, verbatim):

````text
# Task: Scaffold a data/ML monorepo using Clean/Hexagonal Architecture

## Context
Build a production-ready monorepo for a platform that does **data extraction, data cleaning,
and machine learning** (training, a model registry, inference).
The architecture copies an existing TypeScript monorepo with these properties:
- All business logic lives in one shared `core` package, split into modules.
- Each module has three layers: domain / application (ports + services) / infrastructure (adapters).
- Dependencies are wired by hand in one composition root; no DI framework.
- The HTTP layer is thin: controllers have no logic, every response is `{ "data": ... }`,
  and one error handler maps domain errors to HTTP status codes.
- Background jobs run in a separate worker app with one processor per job, and processors call core services.
- Every module has a mirror in each layer, with the same name everywhere:
  `packages/core/.../<module>` <-> `apps/api/.../<module>` <-> `apps/web/src/features/<module>`.

## Stack
- Monorepo: Turborepo + pnpm workspaces (JS) and a uv workspace (Python).
  Every Python app/package also has a `package.json` whose scripts call `uv run ...`,
  so `turbo run dev|lint|test|check-types|build` runs everything.
- Backend: Python 3.12, FastAPI, Pydantic v2, SQLAlchemy 2 (async, asyncpg).
- Database/Storage/Auth: Supabase (Postgres, Storage with a bucket, Auth with JWT).
- Worker: Celery + Redis, placed behind a `JobQueuePort` so it can be swapped later (e.g. Supabase pgmq).
- Data/ML: polars (or pandas), pandera for data contracts, scikit-learn
  (extensible to other trainers), joblib/ONNX for model artifacts.
- Frontend: React 19 + Vite + TypeScript, React Router (or TanStack Router), TanStack Query,
  Zustand, react-hook-form + Zod, Tailwind 4 + shadcn/ui, Supabase JS client (auth only).
- Quality: ruff, mypy (strict) or pyright, pytest + pytest-asyncio; ESLint, Prettier, Vitest,
  Testing Library, MSW; Playwright for e2e; lefthook or husky + lint-staged.

## Repository layout
```
.
├── apps/
│   ├── api/                  # FastAPI, thin HTTP layer
│   │   └── src/api/
│   │       ├── main.py       # app factory, routers, middlewares, error handler
│   │       ├── deps.py       # FastAPI Depends(...) that read from the container
│   │       ├── middleware/   # auth (Supabase JWT/JWKS), request logging, CORS, rate limit
│   │       └── modules/<module>/{router.py, controller.py, schemas.py}
│   ├── worker/               # Celery app
│   │   └── src/worker/{celery_app.py, processors/<job>.processor.py, schedules.py}
│   └── web/                  # React + Vite
│       └── src/{app, routes, features/<module>/{api,hooks,components,schemas,types.ts},
│                lib/{api-client.ts, supabase.ts}, providers, stores}
├── packages/
│   ├── core/                 # Python: ALL business logic
│   │   └── src/core/
│   │       ├── container.py  # composition root (manual DI)
│   │       ├── config.py     # pydantic-settings, single typed config
│   │       ├── shared/{domain/errors.py, application/ports, infrastructure/{db,storage,supabase}}
│   │       └── modules/<module>/
│   │           ├── domain/{entities.py, value_objects.py, errors.py}
│   │           ├── application/{ports.py, services/}
│   │           ├── infrastructure/{mappers.py, persistence/sqlalchemy/, adapters/}
│   │           └── __init__.py   # public API of the module (barrel)
│   ├── api-client/           # TS types generated from FastAPI OpenAPI (openapi-typescript)
│   ├── ui/                   # shadcn/ui + Tailwind design system
│   ├── eslint-config/  └── typescript-config/
├── supabase/                 # Supabase CLI project: config.toml, migrations/, seed.sql
├── notebooks/                # exploration only; never imported by apps
├── docs/{architecture.md, module-creation-guide.md, runbooks/}
├── e2e/                      # Playwright
├── docker-compose.dev.yml  docker-compose.prod.yml
├── .github/workflows/{ci.yml}
├── AGENTS.md  (plus one AGENTS.md per app)
├── turbo.json  pnpm-workspace.yaml  pyproject.toml (uv workspace root)  .env.example
```

## Core modules (one vertical slice each)
1. `source` – registered data sources (API, CSV/Excel upload, DB, scraping), plus credentials
   encrypted at rest. Port: `SourceConnectorPort` with one adapter per source type.
2. `extraction` – extraction runs: pulls raw data from a source and stores it in the bucket at
   `raw/{dataset_id}/{run_id}.parquet`. Tracks status, row counts, and errors.
3. `dataset` – dataset metadata and **immutable versions** (raw -> cleaned -> features),
   each with a schema snapshot, row count, checksum, and storage path.
4. `cleaning` – declarative cleaning pipelines: an ordered list of steps (dedupe, null strategy,
   type casting, outlier rules, normalization). Port: `CleaningStepPort`.
   A data contract (pandera) is checked after cleaning and writes a quality report.
5. `training` – training jobs: dataset version + algorithm + hyperparameters
   -> trained model + metrics. Port: `ModelTrainerPort` (sklearn adapter first).
6. `model_registry` – model versions, metrics, stage (`staging`/`production`/`archived`), and the
   artifact path `models/{model_id}/{version}/model.joblib` in the bucket. Port: `ModelArtifactStoragePort`.
7. `inference` – batch and online predictions that use the production model.
   Model loading is cached and swapped when a new version is promoted.
8. `job` – generic job tracking (queued/running/succeeded/failed, progress, logs), shared by
   extraction, cleaning, and training.
9. `auth` / `user` – an adapter that verifies Supabase Auth JWTs, plus roles/permissions
   (`admin`, `analyst`, `viewer`).

## Non-negotiable rules
- `domain/` is pure Python: no FastAPI, SQLAlchemy, Supabase, polars, or sklearn imports.
- `application/` depends only on `domain/` and its own `ports.py` (Protocols/ABCs). Services
  receive ports through `__init__`.
- Concrete libraries (SQLAlchemy, supabase-py, polars, sklearn, Celery) appear only in
  `infrastructure/` or the composition root.
- `container.py` builds every repository, adapter, and service by hand. No DI framework, so every wire can be traced.
- ORM models are never exported from a module; mappers convert ORM <-> domain entities.
- Controllers in `apps/api` hold no business logic: parse input, call one service, return `{ "data": ... }`.
- Domain errors (`NotFoundError`, `ConflictError`, `ValidationError`, `ForbiddenError`,
  `UnauthorizedError`) are mapped to HTTP status codes in ONE exception handler. Error body:
  `{ "error": { "code": "...", "message": "..." } }`.
- Long-running work (extraction, cleaning, training, batch inference) NEVER runs in the request:
  the API enqueues a job through `JobQueuePort` and returns `202` + `job_id`; the worker processor
  calls the core service. The frontend polls `/jobs/{id}` (or later subscribes through Supabase Realtime).
- The frontend NEVER imports Python code; it uses types from `packages/api-client`
  (regenerated from `/openapi.json` with a `turbo run generate:api` task).
- The frontend uses Supabase only for Auth. All data and file access goes through FastAPI.
  File uploads use signed upload URLs issued by the API.
- Secrets live only in `.env` (never committed); `.env.example` lists every variable.
  The service-role key is used only by the api/worker, never by the frontend.

## Supabase
- The Supabase CLI owns the schema: SQL migrations in `supabase/migrations/` are the source
  of truth (no ORM auto-create). Local dev uses `supabase start`.
- One migration creates the private bucket `datasets` (`insert into storage.buckets ...`) and
  storage policies. Bucket prefixes: `raw/`, `clean/`, `features/`, `models/`, `reports/`.
- RLS is enabled on every table. The API connects with the service role and enforces
  authorization in the application layer. Policies still protect direct access.
- Tables (minimum): sources, extraction_runs, datasets, dataset_versions, cleaning_pipelines,
  cleaning_runs, training_jobs, models, model_versions, predictions_batches, jobs, user_roles.
  Use UUID PKs and `created_at`/`updated_at` timestamps.

## Frontend (apps/web)
- One feature folder per core module: `api/` (fetchers that use the typed client), `hooks/`
  (TanStack Query hooks with query-key factories), `components/`, `schemas/` (Zod for forms),
  `types.ts` (re-exports/narrowing from `api-client`).
- Use the container/presentational pattern; design-system components come from `packages/ui`.
- Screens: login, sources, extraction runs, dataset explorer (version diff + quality report),
  cleaning pipeline builder, training jobs, model registry (promote/archive), inference playground,
  and a jobs monitor.

## Testing & tooling
- Core: unit tests per service using in-memory fakes of the ports, plus integration tests
  for the SQLAlchemy repos against local Supabase.
- API: httpx `AsyncClient` tests per router, with the services replaced through the container.
- Worker: processor tests with Celery in eager mode.
- Web: Vitest + Testing Library + MSW. Playwright e2e for the happy path
  (upload CSV -> clean -> train -> predict).
- CI: lint, type-check, test, and build for Python and TS through turbo, plus the Supabase migrations check.
- Docker: Dockerfiles for api, worker, and web; `docker-compose.dev.yml` with Redis
  (Supabase runs through its CLI).

## Deliverables
1. The full scaffold above, with ONE complete reference module (`dataset`) implemented end to end
   in every layer (core -> container -> api router -> web feature) plus its tests.
2. The `extraction` -> `cleaning` -> `training` flow wired with stubs that run through the worker.
3. `docs/module-creation-guide.md`: a step-by-step tour of how a module flows through every
   layer, a checklist for adding a new module, and the non-negotiable rules table.
4. A root `AGENTS.md` and one `AGENTS.md` per app with commands and conventions.
5. `README.md` with setup: `pnpm i`, `uv sync`, `supabase start`, `pnpm dev`.

## Acceptance criteria
- `pnpm turbo run lint check-types test build` passes from a clean clone.
- `supabase db reset` applies every migration and creates the `datasets` bucket.
- Uploading a CSV through the web app creates a dataset version stored in the bucket,
  and the API returns `{ "data": ... }`.
- No `domain/` or `application/` file imports infrastructure libraries
  (enforce with import-linter or a ruff rule).

## Non-goals (for now)
Multi-tenancy, feature store, distributed training, MLflow integration
(keep `ModelRegistryPort` so it can be added later).
````

- L2 (2026-12-03, environment evidence): node v26.13.1, npm 12.2.2, uv 0.12.23, Python 3.12.3 and docker 29.10 are installed. pnpm, the supabase CLI and redis-server are **not** installed. pnpm 12.26.0 runs through `npx -y pnpm@12.26.0`, and the parent keeps a PATH shim for it outside the repository. Without the supabase CLI, `supabase db reset` and the integration tests cannot be verified locally; that stays pending until the CLI is installed.
- L3 (2026-12-03, routing): large task (separate deliverables, many sessions' worth). T2/T3/T4 run as parallel writers with disjoint edit surfaces; T5 continues the backend writer; T6 seam check inline.
- L4 (2026-12-03, T4 evidence): CI `supabase` job uses `supabase start -x ...` (not `db start`) because the bucket row needs the storage schema. lefthook hooks are installed with `pnpm exec lefthook install` (pnpm 12 `allowBuilds: {lefthook: false}`). The README must say so; the parent fixes that in T6.
- L5 (2026-12-03, T3 evidence): web pinned typescript ~6.0.3. MSW 3 renamed the option to `onUnhandledFrame`. openapi-fetch now resolves fetch lazily for MSW. The hand-written `openapi.json` guessed the T5 DTOs, so the parent regenerates it from the real API in T6. turbo cannot spawn the npx pnpm shim (Exec format error); the parent installed real pnpm 12.26.0 in scratch.
- L6 (2026-12-03, T2 evidence): uv 0.12 needs a virtual root (`package = false`). Storage uses httpx against the Storage REST API (no supabase-py). There is no unit of work (one short transaction per repo call). Schema names are generated as `DataResponse_DatasetOut_`. RED was a collection-time ImportError for the whole test set.
- L7 (2026-12-03, RDD): RDD is on (global). Assessing a9ec7d6..be9d152 gives risk high (auth hot path, CI shell, escalation item 2), but that candidate has 21,740 lines across 324 paths. The independent verifier for item 2 runs on be9d152 first. Native review is then scoped to the backend commit alone (base c01c936).
- L8 (2026-12-03, T5 evidence): connectors api/database/scraping are stubs that return a sample table, and file reads a CSV from the bucket. Batch predictions go to `reports/{dataset_id}/predictions/{batch_id}.parquet`. A pandera violation is recorded (`passed=false`) and does not abort the run. There is an extra `GET /cleaning/runs`. execute() records failures without a Celery retry.
- L9 (2026-12-03, T6 seam): the regenerated schema renamed the request DTOs (`*In`), so web types and mocks were mapped and `ErrorBody` became `ErrorResponse`. A pnpm 12 npm package is a shebang-less launcher; turbo needs a wrapper that runs `node .../pnpm.mjs`, which is only a local environment issue. Turbo outputs were tidied. The README has the lefthook install step.
- L10 (2026-12-03, RDD): assessing c01c936..HEAD (committed-only) gives high (auth hot path + escalation item 2), 316 files and 17,608 lines. Lenses risk and reliability. START returned consent_required, which is pending the user's decision. Unverified: `supabase db reset` (no CLI), the e2e happy path (needs the full stack), Docker image builds.
- L11 (2026-12-03, RDD): the user chose "Skip this time" for c01c936..HEAD. The declined invocation returned `stale_target_identity` because the doc commit de037b7 moved HEAD after negotiation. Decline creates no record either way, so nothing was re-asked. Native review outcome: declined.
