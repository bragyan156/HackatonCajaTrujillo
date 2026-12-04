# Feature: evidence-module

Objective: an `evidence` module with two upload options: photos kept as visual evidence, and images with data (receipts, invoices, handwritten sales notebooks) whose data is extracted, reviewed by the advisor and shown to the manager as figures.
Branch: `feat/evidence-module`. Delivery: `ask-on-risk`. Test runners: pytest (core, api, worker), Vitest (web), through `pnpm turbo run ...`.

## Specs

Quoted fragments are verbatim from the Log. Lines marked **Assumption** are parent decisions where the request was silent.

- **S1 Two upload options.** "Quiero crear un modulo que tenga dos opciones para subir datos." "Una va a ser solo imagenes para evidencia visual y el otro va a subir imagenes con datos". Module name `evidence`, mirrored in core, api and web (**Assumption**). Context: CAUCE "Gestión de intervenciones y casos -> Registro de observaciones y evidencias (fotografías, videos, documentos y registros de ventas)" (`desafios/CAUCE_modulos.md`).
- **S2 Visual evidence.** "solo imagenes para evidencia visual": the image is uploaded through a signed upload URL issued by the API and stored with its metadata; nothing is extracted. **Assumption**: metadata is a free-text `client_code` (no client module exists yet) and an optional description; accepted types are JPEG, PNG and WebP up to 10 MB.
- **S3 Data extraction.** "tenemos que buscar una forma de estraer esos datos de las imagenes". The images are "De todo un poco, pueden ser desde boletas a un cuaderno escrito a mano". Extraction never runs in the request: the API creates a job (`image_extraction`) and returns `202` + `job_id`; the worker calls the core service, which calls an `ImageDataExtractorPort`. **Assumption**: the adapter is Claude vision (`claude-opus-5-5`, structured output), chosen because handwriting rules out plain OCR; it runs only when `ANTHROPIC_API_KEY` is set, otherwise the job fails with a clear "not configured" error. Images are downscaled before sending. Extracted fields: document type, document date, currency, line entries (date, description, quantity, unit price, amount, income or expense), total, confidence, warnings.
- **S4 Human review.** **Assumption** (proposed to the user, not objected): extracted data starts as a draft; an advisor (writer role) can correct it and confirm it. Only confirmed data counts for the manager.
- **S5 Manager view.** "poder mostrarlas como datos mas visibles para que el jefe tome la desicion". A summary over confirmed documents, filterable by client: total income, total expense, net, document count, amounts per date and per document type.
- **S6 Roles.** **Assumption**: writer roles (`admin`, `analyst`) upload, correct and confirm; every authenticated user (including `viewer`) reads the list, detail, image and summary.

## Tasks

| ID | Specs | Route | Status | Evidence |
| --- | --- | --- | --- | --- |
| T1 | S1-S6 | inline | done | `ee86c80`: core 139 unit + 5 integration (scratch Postgres 17 with Supabase stubs) |
| T2 | S1-S6 | inline | done | `201819f`: api 42 tests, worker 7 tests, api-client regenerated |
| T3 | S1, S2, S4, S5 | inline | done | `828c015`: web 19 Vitest (MSW), eslint, tsc, vite build; summary chart checked by screenshot in light and dark mode |
| T4 | S1-S6 | delegated (verifier) | done | independent verification: Risk items 1/3 (migration rewrites `jobs_type_check`), 2 (role guards), 5 (new `anthropic`/`pillow` deps, client images sent to an external API) |

Route evidence: one dependent chain (web needs the generated client), so no Writer trigger; inline.

## Log

- **L1** (2026-12-03, user): "Primero dime que esta implementado en este proyecto. Quiero crear un modulo que tenga dos opciones para subir datos. Revisa /desafios/cauce . Una va a ser solo imagenes para evidencia visual y el otro va a subir imagenes con datos, tenemos que  buscar una forma de estraer esos datos de las imagenes para poder mostrarlas como datos mas visibles para que el jefe tome la desicion"
- **L2** (2026-12-03, parent): proposed the `evidence` module, Claude vision behind a port (OCR as the local alternative) and a mandatory review step; flagged that client data goes to an external API and needs the institution's approval.
- **L3** (2026-12-03, user): "De todo un  poco, pueden ser desde boletas a un cuaderno escrito a mano"
- **L4** (2026-12-03, parent): T1 RED/GREEN observed for the signed download URL (2 failing tests, then green). The other core tests were written right after the code, not before. The integration test caught a real bug: SQLAlchemy stored `None` as JSON `null` in JSONB, which broke the table checks; fixed with `JSONB(none_as_null=True)`. Supabase CLI is not installed, so the migration was verified on a throwaway `postgres:17-alpine` with stubbed `auth` schema and roles (storage migration not exercised).
- **L5** (2026-12-03, parent): T3 written inline. The web tests were written after the components (no RED observed). `ff313b0` removes invalid `# fmt: skip` comments that T1 committed (ruff RUF028). `gentle-ai review assess --base-ref main --committed-only` returned `high` / `review_due: true` (`.env.example` configuration change plus escalation for item 5), so an independent verifier runs before native review.
- **L6** (2026-12-03, verifier): S1-S6 met, no blockers; the real Claude call is unverified (needs network and a key). The migration was probed on scratch Postgres 17: old job types stay valid, `image_extraction` is accepted, `bogus` is rejected, and the evidence checks reject invalid rows. Advisories, not fixed: the summary adds amounts across currencies (the web warns when currencies mix); a whitespace-only `ANTHROPIC_API_KEY` selects the Claude adapter; photo size is not enforced server-side; Supabase RLS and the bucket were tested only with stubs. The verifier's role probes became `apps/api/tests/test_evidence_roles.py` (api 51 tests).
- **L7** (2026-12-03, user): granted the native review. START then failed with `lens_context_budget_exceeded` (80 files, 7596 lines), and no authority was created. The user then chose "Omitir la revisión". Verification rests on the independent verifier (L6) and the suites.
