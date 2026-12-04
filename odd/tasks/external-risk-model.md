# Feature: external-risk-model

Objective: the platform stops training or running ML models. Risk-monitoring predictions come from an externally deployed model through its API: model 1 now, model 2 later. The web keeps only the `frontend-cauce` screens.
Branch: `feat/external-risk-model` (from `feat/frontend-integration`, c866c88). Delivery: `ask-on-risk`. Test runners: pytest (core, api, worker), Vitest + MSW (web), Playwright e2e (read-only specs).

## Specs

Quoted fragments are verbatim from the Log. Lines marked **Assumption** are parent decisions where the user is silent.

- **S1 Models outside the platform.** "No va a funioncar en nuestra plataforma, sino que lo van a desplegar y se va mostrar los datos mediante api, van a ser dos modelos, pero primero vamos con el primero que se usara para monitoreo de riesgos".
- **S2 Ready for the model API.** "de momento no lo tengo, pero deja listo para cuando me pasen". The backend gets a port for the risk model with an HTTP adapter, configured by env vars, plus a simulated adapter used while the API does not exist.
  - The Monitor de riesgos reads predictions from our API instead of mock data.
  - **Assumption**: we draft the HTTP contract ourselves and document it for the ML team in `docs/contracts/risk-model-api.md`. It is based on model 1 as described in `desafios/informe_datos_cliente.md` (line 161): `prob_emergencia_lluvias` per district (`ubigeo`).
  - The request carries ubigeos, a hazard and a horizon in days. The response gives, per ubigeo: probability, window, confidence, optional signals and an optional daily series.
  - Model 1 covers rainfall only. Hazards without a model show an explicit empty state.
  - **Assumption**: no persistence for now. `clima_distrito_mensual` is monthly and does not fit a days horizon. A short in-memory TTL cache absorbs repeated calls, and model failures surface as a clear error.
  - Exposure figures (clients, balance) keep coming from the demo data until there is a real portfolio.
- **S3 No ML lab in the web.** "quita lo de laboratorio mlm, ya q no se va a correr en la plataforma". The web shows only the interfaces of the `frontend-cauce` branch: "revisa la rama frontend de github y usa solo las interfaces que haya". The login screen stays because real auth needs it, and the evidence feature stays inside Gestiones, Expediente and Reportes.
- **S4 Backend cleanup.** "tambien limpia el proyecto si es que en el backend hay algo de implementar un MLM en la plataforma". ML-platform modules are removed: datasets, sources, extraction runs, cleaning, training, model registry, inference, and their API routes, worker tasks, tests and docs. Auth, evidence (including its OCR job) and the CAUCE schema are kept.
- **S5 Database.** A new migration drops the ML tables. Applying it to the remote Supabase needs the user's OK. A read-only check on 2026-12-03 found all ML tables empty; `jobs` holds only 3 `image_extraction` rows.
- **S6 Checks.** Every package's lint, types, tests and build pass, and the read-only e2e specs pass.

## Tasks

| ID | Specs | Route | Status | Evidence |
| --- | --- | --- | --- | --- |
| T1 | S3, S4, S5 | delegated (writer: parallel with T2; main tree) | done | Removed the 7 ML modules, the `/jobs` API, 4 worker processors, the web lab (9 features), happy-path e2e and the ML deps (polars, pandera, scikit-learn, joblib, zustand). Migration 0005 drops the ML tables and ran on the local DB. core unit 91, core integration 35, api 33, worker 5; web+api-client+e2e 11/11 tasks (web 34 tests). |
| T2 | S1, S2 | delegated (writer: parallel with T1; worktree `../CajaTrujillo-worktrees/risk-model`, because both edit `container.py`, `main.py`, `deps.py`, `config.py`, web mocks and `schema.ts`) | done | 0797bf2, merged in bf7219a. RED: 3 collection errors, then 10/11 and 5/5 failures; GREEN: core risk 61, API risk 11, web monitor 6. |
| T3 | S5, S6 | inline (parent) | done | 0005 applied to the remote Supabase on 2026-12-04 and recorded in `supabase_migrations` | merge T2 into the branch and regenerate `schema.ts`; independent verifier (Risk items 1 and 5: drop-table migration, dependency removal); remote apply after the user's OK; final checks |

## Log

- **L1** (2026-12-03, user): "Creo que no me entendiste cuando te dije que usariamos ub modelo de machhine learning. No va a funioncar en nuestra plataforma, sino que lo van a desplegar y se va mostrar los datos mediante api, van a ser dos modelos, pero primero vamos con el primero que se usara para monitoreo de riesgos"
- **L2** (2026-12-03, user): "de momento no lo tengo, pero deja listo para cuando me pasen, y quita lo de laboratorio mlm, ya q no se va a correr en la plataforma, revisa la rama frontend de github y usa solo las interfaces que haya, tambien limpia el proyecto si es que en el backend hay algo de implementar un MLM en la plataforma"
- **L3** (2026-12-03, parent): `origin/frontend-cauce` is unchanged (bd379f6). The remote DB's ML tables are all empty, `jobs` has 3 `image_extraction` rows, and storage holds only `evidence/` objects.

- **L4** (2026-12-03, parent): explorer map received.
  - ML modules to remove: dataset, source, extraction, cleaning, training, model_registry, inference.
  - Keep: auth, user, evidence and job, because evidence enqueues the `image_extraction` job.
  - Couplings: the evidence API imports `UploadUrlOut` from `api.modules.dataset.schemas`; the bucket is named `datasets` but evidence uses it; `RunStore` in `shared/infrastructure/db/store.py` is used by evidence.
  - Remote DB: `distritos` has 11 rows; `agencias`, `clima_distrito_mensual`, `clientes` and `creditos` are empty.
- **L5** (2026-12-03, T1 writer, checked by the parent):
  - The parent emptied `supabase/seed.sql`, which inserted into `datasets`, and rewrote the module list in `apps/api/AGENTS.md`.
  - The parent also dropped the `sklearn`/`joblib` mypy override and the unused `stores/ui-store.ts` together with `zustand`.
  - Two pre-existing core unit tests built `Settings()` from the developer's real `.env`, which holds the gateway keys, so they failed on this machine. They now pass `_env_file=None`, and one had a `str` where `SecretStr` was expected.
- **L6** (2026-12-03, parent):
  - T2 merged in bf7219a. Conflicts in `container.py`, `main.py`, `deps.py`, `testing/container.py` and `test_config_and_container.py` were resolved by keeping the removals plus the risk wiring. `schema.ts` was regenerated: the API now exposes only `/me`, `/evidence*` and `/risk/*`.
  - The parent added `core.modules.risk` to `.importlinter` and marked `/clima` as real in `docs/modulos-frontend.md`.
  - The dev API had hung mid-reload; the parent restarted the API and the worker.
  - Chrome check as the gerente: `/clima` reads "Zona Norte · modelo simulado" and otherwise looks as before. The nav has only the prototype modules.
  - e2e: 27/27 against :5173.
- **L7** (2026-12-03, independent verifier on c866c88..bf7219a): no blockers; S1-S6 met.
  - Migration 0005 was applied twice to a scratch DB: idempotent, FK-safe, and it drops only the 10 ML tables.
  - `uv lock --check` and a frozen pnpm install pass. No import of a removed dependency remains.
  - The parent fixed three advisories, with RED observed first:
    - The forecast reference day used the UTC date; it now uses the Lima date (`test_reference_day_is_the_date_in_lima_not_utc`).
    - A window spanning two months read "28 al 3 ene"; it now reads "28 dic al 3 ene" (`prediccion.test.ts`).
    - `apps/web/AGENTS.md` still listed Zustand.
  - Left as is, following the contract: every 422 from the model maps to `hazard_not_supported`.
  - Core unit tests: 155. Web tests: 42.
- **L8** (2026-12-04, parent): a fresh run caught one API test that assumed the UTC date (`generated_at` starting with "2026-"). With the Lima reference day, the test clock's 2026-01-01T00:00Z is 2025-12-31, so the test now pins that date (380706f). Fresh checks: API 44, core unit 155, core integration 35, worker 5, web+api-client+e2e 11/11 tasks (`--force`), e2e 27/27. Pending: applying 0005 to the remote Supabase.
- **L9** (2026-12-04, user): "si porfa, luego que todo este commiteado haz un push a la rama OCR de github"
- **L10** (2026-12-04, parent):
  - Before applying 0005 on the remote, the ML tables had 0 rows.
  - 0005 ran in one transaction and was recorded as version 20261203000005.
  - Afterwards no ML tables remain, `jobs_type_check` is `type = 'image_extraction'`, and kept rows are unchanged: jobs 3, evidence 5, user_roles 3, distritos 11.
