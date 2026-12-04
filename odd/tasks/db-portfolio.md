# Database-backed portfolio (CAUCE MVP)

Objective: every screen reads its data from the remote Supabase database and the ML model output instead of front-end mocks or parquet files. Branch `feat/db-portfolio` (from `dev`). Delivery: ask-on-risk. Runners: `pnpm turbo run lint check-types test build`, `uv run --package core pytest`.

## Specs

- S1. Load the synthetic portfolio into the remote Supabase: "Lo ideal seria que los datos de los clientes se puedan subir para validar todo esto." Source: `2026-12-04.zip` (cartera) and `2025-12.zip` (forecast), already unpacked under `data/`. The user chose "Derivar y subir": no schema change; derive what the parquet lacks (agency per province, new rubros from the portfolio README, product and segment from the credit type) with a re-runnable loader, after a trial run in a transaction that is rolled back.
- S2. The API reads the portfolio and the credit-risk forecast from the database, not from parquet. ("todo tiene que salir de la base de datos y del mlm")
- S3. The web stops using `apps/web/src/lib/mock/*` for data that the database holds.
- S4. Risk/ML: model output reaches the screens through the database (`evaluaciones_riesgo`, `clima_distrito_mensual`). Assumption: the climate model server behind `RISK_MODEL_API_URL` does not exist yet; its stored forecast is used.

Constraints: remote DB is shared; the loader only inserts/updates its own rows (deterministic UUIDs) and never deletes the team's seed rows. No migrations on the remote without an explicit request.

## Tasks

- T1 [S1] inline: loader `pnpm portfolio:load-db` (domain rules, parquet source, SQL sink, worker command, tests), dry-run, then upload with `--confirmar`. Status: done (RED import error -> GREEN 26 core + 3 worker tests; gate 27/27; remote load confirmed).
- T2 [S2] inline: SQL portfolio reader + SQL forecast reader wired in `container.py`. Status: pending.
- T3 [S3] inline: web screens read the API only. Status: pending.
- T4 [S4] inline: notifications/alerts and model reports from the database. Status: pending.

## Log

- L1 (2026-12-04, user): "hay q corregir esto, todo tiene que salir de la base de datos y del mlm, revisa la docuementacion que te cargue y valida como es el flujo"
- L2 (2026-12-04, user): "Okay, mira, la idea es trabajar rapido para mostrar el mvp, todo lo vamos a subir a supabase remoto. Lo ideal seria que los datos de los clientes se puedan subir para validar todo esto. Revisa /home/brayan156/Descargas/2025-12.zip o /home/brayan156/Descargas/2026-12-04.zip. Me dicen que ahi esta la cartera. Si necesitas algun datos me avisas"
- L3 (2026-12-04, user decision): "Derivar y subir (Recommended)".
- L4 Evidence: remote DB before load: 8 clientes, 8 creditos, 4 agencias, 11 distritos (team seed). Parquet: 3,000 clientes, 10,702 creditos, 155,542 monthly rows, 149 asesores, 124 agencias, ~650 districts; forecast 2,810 credits x 6 windows, 1,891 districts x 6 months.
- L5 Evidence T1: trial run rolled back and remote counts unchanged; then `pnpm portfolio:load-db --confirmar` (1m18s): distritos 1,891, catalogo_rubros +5, agencias +124, asesores +149, clientes +3,000, creditos +10,702, historial_pagos_mensual +155,542, endeudamiento_externo +135,274, evaluaciones_riesgo +2,810, clima_distrito_mensual +11,346, auditoria +13,975 (triggers). Team seed rows kept. pnpm 12 forwards `--` to scripts: the command accepts both forms. Next: T2.
