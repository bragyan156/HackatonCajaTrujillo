# Database-backed portfolio (CAUCE MVP)

Objective: every screen reads its data from the remote Supabase database and the ML model output instead of front-end mocks or parquet files. Branch `feat/db-portfolio` (from `dev`). Delivery: ask-on-risk. Runners: `pnpm turbo run lint check-types test build`, `uv run --package core pytest`.

## Specs

- S1. Load the synthetic portfolio into the remote Supabase: "Lo ideal seria que los datos de los clientes se puedan subir para validar todo esto." Source: `2026-12-04.zip` (cartera) and `2025-12.zip` (forecast), already unpacked under `data/`. The user chose "Derivar y subir": no schema change; derive what the parquet lacks (agency per province, new rubros from the portfolio README, product and segment from the credit type) with a re-runnable loader, after a trial run in a transaction that is rolled back.
- S2. The API reads the portfolio and the credit-risk forecast from the database, not from parquet. ("todo tiene que salir de la base de datos y del mlm")
- S3. The web stops using `apps/web/src/lib/mock/*` for data that the database holds.
- S5. Real advisor logins: "no existenn estos asesores, hay que crear unos 5 asesores con correos simples como asesor01.com y contraseña: asesor01. y asi los demas." User decisions: "hay que crear los asesores que dicen y asignarele los asesores correscpondientes, pero que todos los datos esten en la base de datos." and "que sea .com y que sean para las 35 de zona norte." Each of the 35 Zona Norte advisors gets `asesorNN@cajatrujillo.com` / `asesorNN` (role analyst, linked in `asesores.user_id`) and sees only their own clients.
- S4. Risk/ML: model output reaches the screens through the database (`evaluaciones_riesgo`, `clima_distrito_mensual`). Assumption: the climate model server behind `RISK_MODEL_API_URL` does not exist yet; its stored forecast is used.

Constraints: remote DB is shared; the loader only inserts/updates its own rows (deterministic UUIDs) and never deletes the team's seed rows. No migrations on the remote without an explicit request.

## Tasks

- T1 [S1] inline: loader `pnpm portfolio:load-db` (domain rules, parquet source, SQL sink, worker command, tests), dry-run, then upload with `--confirmar`. Status: done (RED import error -> GREEN 26 core + 3 worker tests; gate 27/27; remote load confirmed).
- T2 [S2] inline: SQL portfolio reader + SQL forecast reader wired in `container.py`. Status: done (RED/GREEN `test_sql_readers.py`, `test_refreshing.py`; parity DB vs parquet 0 mismatches; gate 27/27).
- T5 [S5] inline: per-user advisor scope + `pnpm advisors:create-users`. Status: done (RED/GREEN `test_portfolio.py`, `test_portfolio_router.py`, `test_create_advisor_users_cli.py`; 35 users created remotely; e2e login OK).
- T3 [S3] inline: web screens read the API only. Status: partial (bb85918: scenario from the stored model run, load error instead of sample data; RED/GREEN `cargar.test.ts`, `RutaProtegida.test.tsx`; web 45 tests). Still invented in `features/portfolio/cargar.ts`: weekly capacity (12 per advisor), contacts this week (0), loss with intervention (80 %), advisor availability, case status by risk level, and every past cut reusing today's exposure and risk mix. They need `intervenciones` and history data (T4).
- T4 [S4] inline: notifications/alerts and model reports from the database. Status: pending.

## Log

- L1 (2026-12-04, user): "hay q corregir esto, todo tiene que salir de la base de datos y del mlm, revisa la docuementacion que te cargue y valida como es el flujo"
- L2 (2026-12-04, user): "Okay, mira, la idea es trabajar rapido para mostrar el mvp, todo lo vamos a subir a supabase remoto. Lo ideal seria que los datos de los clientes se puedan subir para validar todo esto. Revisa /home/brayan156/Descargas/2025-12.zip o /home/brayan156/Descargas/2026-12-04.zip. Me dicen que ahi esta la cartera. Si necesitas algun datos me avisas"
- L3 (2026-12-04, user decision): "Derivar y subir (Recommended)".
- L4 Evidence: remote DB before load: 8 clientes, 8 creditos, 4 agencias, 11 distritos (team seed). Parquet: 3,000 clientes, 10,702 creditos, 155,542 monthly rows, 149 asesores, 124 agencias, ~650 districts; forecast 2,810 credits x 6 windows, 1,891 districts x 6 months.
- L5 Evidence T1: trial run rolled back and remote counts unchanged; then `pnpm portfolio:load-db --confirmar` (1m18s): distritos 1,891, catalogo_rubros +5, agencias +124, asesores +149, clientes +3,000, creditos +10,702, historial_pagos_mensual +155,542, endeudamiento_externo +135,274, evaluaciones_riesgo +2,810, clima_distrito_mensual +11,346, auditoria +13,975 (triggers). Team seed rows kept. pnpm 12 forwards `--` to scripts: the command accepts both forms. Next: T2.
- L6 (2026-12-04): migration `20261204120000_provision_forecast` applied to the remote at the user's request ("Migración nueva (Recommended)"); forecast load in commit 62b3fa8. Native review offered for that commit; user answered "Skip this time".
- L7 Evidence T2: DB readers vs parquet readers, 0 mismatched fields for credits 16,860, zones 11,346, zone months 11,346, clients 2,496, advisors 149, trend 8,747. Each query on the remote takes 5-21 s, so readers make one round trip, are preloaded when the API starts and refreshed in the background every 300 s (a failed refresh keeps the last value).
- L8 (2026-12-04, user): "okay, si bien los datos son inventados para poder usarse en este proyeto, asegurate que todo lo muestren de manera correcta, por ejemplo, [Image #12] no existenn estos asesores, hay que crear unos 5 asesores con correos simples como asesor01.com y contraseña: asesor01. y asi los demas."
- L9 (2026-12-04, user decisions): "hay que crear los asesores que dicen y asignarele los asesores correscpondientes, pero que todos los datos esten en la base de datos." / "que sea .com y que sean para las 35 de zona norte."
- L10 Evidence T5: zone advisors are matched by `upper(distritos.departamento)` (the team seed stores "La Libertad"). `pnpm advisors:create-users --confirmar`: 35 auth users, confirmed, role analyst, 35 distinct `asesores.user_id`. asesor02 logs in and sees Luz Castillo (AS-1301-02), 30 clients; asesor28 sees Miguel Sánchez (AS-1401-01), 46 clients. Next: T3.
- L11 (2026-12-04, user): "si, haz de la manera mas rapida porfa". Evidence T3: the screens already read the API through `cargar.ts`; the leaks were the silent fallback to `lib/mock` sample data and the hard-coded scenario.
