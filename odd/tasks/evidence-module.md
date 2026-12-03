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
| T1 | S1-S6 | inline | in progress | core domain, services, adapters, migration, unit tests |
| T2 | S1-S6 | inline | pending | api router + worker processor + tests, regenerate api-client |
| T3 | S1, S2, S4, S5 | inline | pending | web feature (upload options, review, summary) + tests |

Route evidence: one dependent chain (web needs the generated client), so no Writer trigger; inline.

## Log

- **L1** (2026-12-03, user): "Primero dime que esta implementado en este proyecto. Quiero crear un modulo que tenga dos opciones para subir datos. Revisa /desafios/cauce . Una va a ser solo imagenes para evidencia visual y el otro va a subir imagenes con datos, tenemos que  buscar una forma de estraer esos datos de las imagenes para poder mostrarlas como datos mas visibles para que el jefe tome la desicion"
- **L2** (2026-12-03, parent): proposed the `evidence` module, Claude vision behind a port (OCR as the local alternative) and a mandatory review step; flagged that client data goes to an external API and needs the institution's approval.
- **L3** (2026-12-03, user): "De todo un  poco, pueden ser desde boletas a un cuaderno escrito a mano"
