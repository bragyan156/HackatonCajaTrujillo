# Architecture

## Hexagonal layers

All business logic lives in one Python package, `packages/core`, split into modules. Each module has three layers.

```mermaid
flowchart TB
  subgraph Module["core/modules/NAME"]
    Domain["domain<br/>entities, value objects, errors (pure Python)"]
    App["application<br/>ports.py + services/"]
    Infra["infrastructure<br/>mappers, persistence/sqlalchemy, adapters"]
  end
  App --> Domain
  Infra --> App
  Infra --> Domain
  Container["container.py<br/>composition root"] --> Infra
  Container --> App
  API["apps/api"] --> Container
  Worker["apps/worker"] --> Container
```

Modules: `source`, `extraction`, `dataset`, `cleaning`, `training`, `model_registry`, `inference`, `job`, `auth`/`user`. Only `dataset`, `job`, and `auth` are fully implemented as reference slices; the `extraction -> cleaning -> training` flow runs through the worker with stubs.

## The dependency rule

Dependencies point inward only: `infrastructure -> application -> domain`.

- `domain/` is pure Python: no FastAPI, SQLAlchemy, Supabase, polars, or sklearn imports.
- `application/` imports only `domain/` and its own `ports.py` (Protocols/ABCs). Services receive ports through `__init__`.
- Concrete libraries (SQLAlchemy, supabase-py, polars, sklearn, Celery) appear only in `infrastructure/` or the composition root.
- A module's public API is its `__init__.py` barrel. ORM models are never exported; mappers convert ORM <-> domain entities.

This is enforced with import-linter contracts (see the rules table in [module-creation-guide.md](module-creation-guide.md)).

## Composition root

`packages/core/src/core/container.py` builds every repository, adapter, and service by hand from the typed settings in `config.py`. There is no DI framework, so every wire can be traced by reading one file. The API reads services from the container through `apps/api/src/api/deps.py` (`Depends(...)`); the worker builds the same container; tests replace services or ports on the container.

## Module mirror

The module name is identical in every layer:

`packages/core/src/core/modules/<module>` <-> `apps/api/src/api/modules/<module>` <-> `apps/web/src/features/<module>`

## Request flow

```mermaid
sequenceDiagram
  participant C as Client (web)
  participant M as Middleware (auth, logging, CORS, rate limit)
  participant R as Router/Controller
  participant S as Core service
  participant P as Ports
  participant A as Adapters (SQLAlchemy, Storage)
  C->>M: HTTP + Bearer JWT
  M->>R: authenticated request
  R->>S: parsed input
  S->>P: calls ports
  P->>A: implemented by adapters
  A-->>S: domain entities
  S-->>R: result
  R-->>C: { "data": ... }
```

Controllers hold no business logic. Success bodies are `{ "data": ... }`. Domain errors (`NotFoundError` 404, `ConflictError` 409, `ValidationError` 422, `ForbiddenError` 403, `UnauthorizedError` 401) are mapped to HTTP status codes in ONE exception handler, with the body `{ "error": { "code": "...", "message": "..." } }`. Unhandled errors return 500 `internal_error`.

## Job flow

Long-running work (extraction, cleaning, training, batch inference) never runs in the request.

```mermaid
sequenceDiagram
  participant W as Web
  participant API as API
  participant Q as JobQueuePort (Celery + Redis)
  participant K as Worker processor
  participant S as Core service
  participant DB as jobs table
  W->>API: POST /api/v1/training/jobs
  API->>DB: create job (queued)
  API->>Q: enqueue(job)
  API-->>W: 202 { "data": { "job_id": ... } }
  Q->>K: deliver task
  K->>S: run (status running, progress, logs)
  S->>DB: update job status
  K->>DB: succeeded / failed + result
  loop polling
    W->>API: GET /api/v1/jobs/{id}
    API-->>W: JobOut
  end
```

`JobQueuePort` hides Celery, so it can be swapped later (for example Supabase pgmq). Subscribing to job updates through Supabase Realtime is a possible future option, not part of this scaffold. Processors live in `apps/worker/src/worker/processors/<job>_processor.py` (note the underscore: `<job>.processor.py` is not an importable module name). Tests run Celery in eager mode, and `JOB_QUEUE_BACKEND=inline` runs jobs in-process for tests only.

## Storage layout

One private Supabase Storage bucket, `datasets` (created by a SQL migration together with its storage policies):

| Prefix      | Contents                         |
| ----------- | -------------------------------- |
| `raw/`      | Uploads and raw dataset versions |
| `clean/`    | Cleaned dataset versions         |
| `features/` | Feature dataset versions         |
| `models/`   | Model artifacts                  |
| `reports/`  | Quality reports                  |

Paths in use:

- Upload (signed upload URL issued by the API): `raw/{dataset_id}/uploads/{upload_id}.csv`
- Raw dataset version (parquet): `raw/{dataset_id}/{version_id}.parquet`
- Extraction output: `raw/{dataset_id}/{run_id}.parquet`
- Model artifact: `models/{model_id}/{version}/model.joblib`

Each dataset version records a schema snapshot, row count, sha256 checksum, and its storage path. Versions are immutable.

## Auth flow

```mermaid
sequenceDiagram
  participant W as Web (Supabase JS, auth only)
  participant SA as Supabase Auth
  participant API as API auth middleware
  participant DB as user_roles
  W->>SA: sign in
  SA-->>W: access token (JWT)
  W->>API: request with Authorization: Bearer
  API->>API: verify JWT (JWKS, or HS256 secret if configured)
  API->>DB: load role for user id
  API-->>W: response (401 invalid token, 403 insufficient role)
```

The browser uses Supabase only for Auth; all data and file access goes through FastAPI. Roles are `admin`, `analyst`, `viewer`, stored in `user_roles`. The API connects with the service-role key and enforces authorization in the application layer; RLS is enabled on every table so policies still protect direct access. The service-role key is used only by api and worker, never by the frontend.

## Persistence

The Supabase CLI owns the schema: SQL files in `supabase/migrations/` are the source of truth (no ORM auto-create). See [runbooks/migrations.md](runbooks/migrations.md).

## Non-goals

Multi-tenancy, feature store, distributed training, MLflow integration (`ModelRegistryPort` is kept so it can be added later).
