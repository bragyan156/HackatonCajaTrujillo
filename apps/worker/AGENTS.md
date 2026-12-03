# apps/worker (Celery)

Python import package `worker` (src layout), npm name `@repo/worker`. Runs background jobs.
One processor per job type; each processor only calls a core service. No business logic here.

## Commands (run from `apps/worker`, or `pnpm turbo run <task> --filter=@repo/worker`)

- `pnpm dev` - `celery -A worker.celery_app:celery_app worker --loglevel=INFO` (needs Redis,
  `docker compose -f docker-compose.dev.yml up redis`).
- `pnpm lint`, `pnpm check-types`, `pnpm test`, `pnpm build` - ruff, mypy (strict), pytest, `uv build`.
- Scheduler: `uv run celery -A worker.celery_app:celery_app beat` (schedule in `schedules.py`).

## Layout

- `celery_app.py` - `celery_app`, built from `core.config.Settings` (`CELERY_BROKER_URL`,
  `CELERY_RESULT_BACKEND`); JSON serialization only; `acks_late`, prefetch 1.
- `runtime.py` - `run_with_container(work)`: builds a fresh core container per task (so async
  engines live on the task's own event loop), runs one coroutine, closes it. Tests inject a
  container with `set_container_factory`.
- `processors/<job>_processor.py` - the Celery task for one job type. Task names come from
  `core.shared.infrastructure.queue.task_names.TASK_NAMES`, the same table `CeleryJobQueue` uses
  to `send_task` by name, so core never imports this app. The task calls
  `container.<module>_service.execute(job_id)`, which drives the job through `JobService`
  (running -> progress -> succeeded | failed). Failures are recorded on the job; the task returns.
- `schedules.py` - beat schedule (currently a placeholder cleanup task).

The file names use `_processor.py` (not `<job>.processor.py`) because dots are not valid in a
Python module name.

## Adding a job type

1. Add the `JobType`, the core service with `start(...)` and `execute(job_id)`.
2. Add the name to `TASK_NAMES`, create `processors/<job>_processor.py`, and list the module in
   `PROCESSOR_MODULES` in `celery_app.py`.
3. Test it in eager mode (`task_always_eager`) with `build_test_container`; tests are synchronous
   because each task calls `asyncio.run`.
