# apps/api (FastAPI, thin HTTP layer)

Python import package `api` (src layout), npm name `@repo/api`. All business logic lives in
`packages/core`; this app only parses input, calls ONE service method and returns `{ "data": ... }`.

## Commands (run from `apps/api`, or `pnpm turbo run <task> --filter=@repo/api`)

- `pnpm dev` - uvicorn with reload on `API_HOST`/`API_PORT` (`python -m api.dev`).
- `pnpm lint` - `ruff check` + `ruff format --check`.
- `pnpm check-types` - `mypy` (strict, pydantic plugin).
- `pnpm test` - pytest. Tests use httpx `AsyncClient` + `ASGITransport` with a container wired
  from in-memory fakes (`core.testing.build_test_container`); no DB, storage or network.
- `uv run python -m api.openapi_export <out.json>` - writes the OpenAPI schema without a server or
  DB. `@repo/api-client` `generate:api` calls exactly this.

## Layout

- `main.py` - `create_app(container=None)`. Without a container, the real one is built in the
  lifespan, so importing `api.main` never connects to anything.
- `deps.py` - `Depends` helpers that read services and the principal from `app.state.container`.
- `error_handlers.py` - the ONE place that maps domain errors to HTTP (422/401/403/404/409, 500
  `internal_error`) with the body `{ "error": { "code", "message" } }`.
- `middleware/` - auth (Bearer -> principal; `/health`, `/openapi.json`, `/docs` public), request
  logging (`X-Request-ID`), in-memory rate limit, CORS (`API_CORS_ORIGINS`).
- `modules/<module>/{router.py, controller.py, schemas.py}` - same module names as
  `packages/core` and `apps/web/src/features`.

## Modules

`dataset` (reference slice), `job`, `user` (`/me`), `source`, `extraction`, `cleaning`, `training`,
`model_registry` (served under `/models`) and `inference`. Endpoints that start background work
(`POST /extractions`, `/cleaning/runs`, `/training/jobs`, `/inference/batch`) return `202` with
`{ "data": { "job_id": ... } }`; clients poll `GET /jobs/{id}`.

## Conventions

- Controllers hold no logic: no branching on business rules, no repositories, no ORM.
- Every success body is `DataResponse[T]` (`api.schemas`); response models must be precise because
  the web types are generated from the OpenAPI schema. DTO names follow Contract C1.
- Long-running work is never done in a request: enqueue through `JobService.create_and_enqueue`
  and return `202` with `JobAcceptedOut` (see `api.modules.job.schemas`).
- Set an explicit `operation_id` on every route (it becomes the generated client function name).
- New module: add `modules/<name>/` here, include its router in `main.py`, expose the service on
  the core `Container`, and replace it in tests through the container.
- After changing any route or schema run `pnpm turbo run generate:api` and commit the regenerated
  `packages/api-client` files.
