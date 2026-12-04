# Feature: cauce-schema

Objective: the CAUCE operational database (clients, loans, monthly payments, external debt, interventions, advisors, district climate, risk scores, alerts, audit) as a Supabase migration, built from `desafios/informe_datos_cliente.md` and `desafios/CAUCE_modulos.md`.
Branch: `feat/cauce-schema` (from `feat/evidence-module`). Delivery: `ask-on-risk`. Test runner: pytest integration tests in `packages/core` against the local Supabase (`DATABASE_URL` passed explicitly, never the remote one).

## Specs

Quoted fragments are verbatim from the Log. Lines marked **Assumption** are parent decisions where the documents are silent.

- **S1 Entities.** "haz la base de datos, de manera inteligente. Revisa los dos .md que hay en la carpeta /desafios". Tables and columns follow `informe_datos_cliente.md` §1 (names verbatim, Spanish): `clientes`, `catalogo_rubros`, `creditos`, `historial_pagos_mensual`, `endeudamiento_externo`, `intervenciones_cauce`, plus the advisors/agencies structure. Allowed values and `>= 0` / `> 0` restrictions from the tables become `check` constraints.
- **S2 Climate crossing.** "Llave geográfica y temporal exacta": `ubigeo` is `char(6)` with leading zeros, `periodo` is `YYYY-MM`. District risk (CENEPRED: `inund_riesgo_nivel`, `mm_riesgo_nivel`, `vias_km`) and monthly climate (`prob_emergencia_climatica`, `lluvia_anom_lag1_mm`, `lluvia_3m_mm`, `icen_lag1`, `nino_costero`) are stored per `ubigeo` and per `ubigeo × periodo`.
- **S3 Analytic dataset.** §4 "Dataset analítico de entrenamiento combinado (cliente × mes)" is a view at `credito_id × periodo` with the derived features and the target `deterioro_60d` ("alcanza `dias_atraso > 8` o emigra de calificación SBS `Normal` hacia `CPP` o peor en `t+1` o `t+2`"). §5 rules: no leakage (inputs up to `t`), split grouped by `cliente_id`, "DNI, RUC, nombres y dirección textual ... nunca ingresan al dataset analítico".
- **S4 Modules support.** `CAUCE_modulos.md`: risk levels "verde, amarillo, naranja, rojo" with an explanation of factors (module 3), notifications and tasks (module 6), interventions with evidence (module 4), provisions summary and migration between SBS categories (manager modules 1, 3), "Trazabilidad: historial de accesos, modificaciones, recomendaciones, decisiones e intervenciones".
- **S5 SBS rules.** **Assumption** (SBS Res. 11356-2008): the minimum provision rates by category × guarantee type and the days-past-due thresholds for the category are SQL functions, so provisions can be recalculated instead of only stored.
- **S6 Access.** **Assumption**: the API (service role) is the only door to client data: business tables have RLS on and no policy; catalogs and climate are readable by `authenticated`.
- **S7 Remote.** Applying to the remote Supabase (`qafaftikidetlbdhkdnc`) needs the user's OK (L3 of the previous feature: "No, lo hago yo").

## Tasks

| ID | Specs | Route | Status | Evidence |
| --- | --- | --- | --- | --- |
| T1 | S1-S6 | inline | done | migration `20261203000004_cauce_schema.sql`; RED 25 failing, GREEN 25 passing (`tests/integration/test_cauce_schema.py`), core integration 30 and unit 139 passing |
| T2 | S1-S6 | delegated (verifier) | done | S1-S6 met; blocker B1 fixed (RED 3 failing, GREEN 37 integration passing after `supabase db reset`) |
| T3 | S7 | inline | done | 0001-0004 applied on remote (one transaction each, recorded in `supabase_migrations.schema_migrations`); 27 tables, 3 views, bucket `datasets`, RLS on everywhere |

Route evidence: one migration and its tests; no Writer trigger, so it stays inline.

## Log

- **L1** (2026-12-03, user): "haz la base de datos, de manera inteligente. Revisa los dos .md que hay en la carpeta /desafios"
- **L2** (2026-12-03, user, earlier): "dejalo asi como esta mejor, solo revisa que se levante correctamente, que este conectada con la base de datos. Luego valida lo que se implemento usando el mcp de chrome"
- **L3** (2026-12-03, parent): the remote DB is reachable only through the IPv4 session pooler (`aws-0-us-east-2.pooler.supabase.com:5432`); it was empty. `packages/core/tests/integration/conftest.py` deletes rows from the DB at `DATABASE_URL`, which `.env` now points to the remote, so integration tests must always get an explicit local `DATABASE_URL`.
- **L4** (2026-12-03, parent): T1 written test-first (RED: 25 failing; GREEN: 25 passing on local Supabase via `supabase migration up`). Design choices:
  - `agencias_asesores` split into `agencias` and `asesores`; `asesores.user_id` links an advisor to their login.
  - `ubigeo` and `periodo` are domains.
  - Composite foreign keys keep a client's sector consistent with its activity, and an intervention's loan consistent with its client.
  - `pago_parcial_flag` and `dependencia_climatica_max` are generated columns.
  - Added tables: `distritos` and `clima_distrito_mensual` (climate crossing), `evaluaciones_riesgo` (scores and factors), `alertas` (module 6), `auditoria` (actor from `app.user_id` or `auth.uid()`), `tasas_provision_sbs`.
  - `evidence.intervencion_id` links evidence to an intervention.
  - Views: `v_cartera_actual`, `v_intervenciones` and `v_dataset_entrenamiento` (45 columns of §4; months are joined by date; the target is NULL when unknown).
  - Seeds: the 11 Trujillo districts, 20 activities (**Assumption**: sensitivity values to be tuned with the business team), and the SBS rates.
  - One flaky run was caused by leftover evidence rows from the browser validation, not by this change.
- **L5** (2026-12-03, user): answered "Sí, aplicarlas" to applying the 4 migrations (0001-0004) on the remote Supabase once the verifier finishes.
- **L6** (2026-12-03, verifier): S1-S6 met. Blocker B1: `calificacion_por_atraso('microempresa', NULL)` returned `'perdida'`. Fixed in one correction batch: both SBS functions are `strict`, and negative days give NULL. The same batch also fixed these advisories:
  - the split hash uses `bigint`, so `abs()` cannot overflow;
  - foreign-key indexes were added on `alertas` and `intervenciones_cauce.credito_id`.

  The verifier probes were added as tests. Advisories not fixed:
  - the dataset reads the loan snapshot (reprogramming, guarantee) as of today, not as of `t`;
  - the target only counts a move out of `normal`, as §3 says (§4 says "empeora");
  - the 0.7 % mortgage rate is hardcoded in the function;
  - the migration cannot be re-run (it fails cleanly).
- **L7** (2026-12-03, parent): applied 0001-0004 on the remote through the session pooler and recorded them in `supabase_migrations.schema_migrations`, so the Supabase CLI will not re-run them. A read-only check found 27 tables, 3 views, the `datasets` bucket, the seeds (11 districts, 20 activities, 20 SBS rates), no table with RLS off, and working SBS functions.
