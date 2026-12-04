# Feature: frontend-integration

Objective: the `frontend-cauce` prototype (StefanoY) becomes the official `apps/web`, keeping its design and UI, wired to the real Supabase login, roles and the evidence/OCR module.
Branch: `feat/frontend-integration` (from `OCR`; merge commit 150bec0 keeps bd379f6 by StefanoY). Delivery: `ask-on-risk`. Test runner: Vitest + MSW in `apps/web`; core/api pytest unchanged.

## Specs

Quoted fragments are verbatim from the Log. Lines marked **Assumption** are parent decisions where the user is silent.

- **S1 Keep the design.** "quiero que hagas un pull de la rama frontend del repo de github, es el diseño del front mejorado. Revisa si lo puedes usar para hacer un merge con esto conservando el diseño y la ui". The prototype's look (tokens, layout, components, pages) is kept as is.
- **S2 Official app.** Chosen option: "Diseño nuevo = app oficial (Recomendado)": the prototype becomes `apps/web` in the pnpm/turbo monorepo; there is a single web app.
- **S3 Real login and roles.** Supabase email login replaces the profile switcher; the profile comes from the real role (**Assumption**: `admin` → jefe, `analyst` → asesor, `viewer` → read-only asesor view).
- **S4 Evidence with OCR.** The real evidence module (photo upload, document upload with OCR, review and confirm, manager summary) works inside the new design (**Assumption**: in Gestiones and the client Expediente).
- **S5 Mock modules stay.** Climate, scenarios, portfolio and reports keep the prototype's demo data until a backend exists, and say so.
- **S7 ML views in the new design.** To the question about the ML pipeline screens (Datasets, Sources, Extraction, Cleaning, Training, Models, Inference, Jobs) the user answered: "Crea estas vistas manteniendo el diseño e intefaces del frontend que jalamos de github". They are rebuilt with the prototype's tokens and components, reuse the existing data hooks, and the ML backend is not touched. **Assumption**: they form a "Laboratorio ML" group in the navigation, visible to the same roles as today, with writes gated by the existing role checks.
- **S6 Checks.** The web lint, type check, tests and build pass (`turbo run lint check-types test build --filter=@repo/web`; baseline before the change: 6/6 tasks, 19 tests).

## Tasks

| ID | Specs | Route | Status | Evidence |
| --- | --- | --- | --- | --- |
| T0 | S1 | inline | done | merge commit 150bec0, no conflicts; prototype builds (`tsc -b` exit 0) and runs |
| T1 | S1, S2, S3 | delegated (writer: context backstop) | done | prototype in `apps/web`, `frontend/` removed; RED 6/10 then GREEN 10/10 (`RutaProtegida.test.tsx`); web 6/6 tasks, 17 tests; parent checked in Chrome that `/login` → `/dashboard` (gerente) looks the same as the prototype and shows the real email |
| T2 | S4 | delegated (writer: parallel with T3) | done | Evidence/OCR is inline in the Gestiones "Evidencias" tab (`?tab=evidencias`), the Expediente's Economía tab and the jefe's Reportes. RED 10/12, GREEN 12/12. The parent fixed the asesor dashboard counter so it comes from the API (RED 1/2, GREEN 2/2) and the header copy. |
| T3 | S7 | delegated (writer: parallel with T2) | done | The 8 ML screens are in the new design under the "Laboratorio ML" nav group, on the same paths as before. RED 43/43, GREEN 58/58. Seam check: web 6/6 tasks, 79 tests. |
| T4 | S5, S6 | delegated (writer: context backstop) | done | The e2e tests use the new Spanish UI and log in (`e2e/fixtures/sesion.ts`); 27/27 prototype specs pass against :5173 with remote Supabase; `happy-path` is only lint/type checked because it writes data. `@repo/ui` and `lucide-react` were removed from web. README and docs updated. Web+e2e 8/8 tasks. |

## Log

- **L1** (2026-12-03, user): "vamos a continuar, ahora hay q mejorar el diseño, pero antes, quiero que hagas un pull de la rama frontend del repo de github, es el diseño del front mejorado. Revisa si lo puedes usar para hacer un merge con esto conservando el diseño y la ui"
- **L2** (2026-12-03, parent): the branch is `origin/frontend-cauce` (1 commit, bd379f6, StefanoY). It only adds `frontend/` and 2 docs, so it merges with no conflicts. It is a separate npm app with mock data only (no auth, no API, "No hay OCR"), and it differs from `apps/web` in its router, TS, vite and icons.
- **L3** (2026-12-03, user): chose "Diseño nuevo = app oficial (Recomendado)".
- **L4** (2026-12-03, user, on the ML screens): "Crea estas vistas manteniendo el diseño e intefaces del frontend que jalamos de github"
- **L5** (2026-12-03, parent): routes. T1 is delegated because the parent context is near its backstop. T2 and T3 are independent units with disjoint edit surfaces, run in parallel after T1. Risk: T1 touches the route guard (item 2), so it gets an independent verifier.
- **L6** (2026-12-03, T1 writer, checked by the parent):
  - The session keeps the shape of `useSesion()` and adds `email`, `rol` and `soloLectura`. The guard is `app/layouts/RutaProtegida.tsx` and the login page is `features/auth/PaginaLogin.tsx`.
  - Deleted tests to be rewritten: `evidence-flow.test.tsx` in T2 and `dataset-flow.test.tsx` in T3. Old pages remain readable at `git show 150bec0:apps/web/src/routes/<file>`.
  - The e2e specs moved to `e2e/tests/` and still assume no login (T4). `tiempo.spec.ts` data cases moved to vitest (`lib/mock/cortes-cartera.test.ts`).
  - The JS bundle is about 965 kB (Vite warning only).
- **L7** (2026-12-03, parent): T1 committed as ea6009a. T2 and T3 writers launched in parallel with disjoint edit surfaces; T3 owns `app/router.tsx` and the nav, and the parent wires any `evidenceRoutes` from T2. An independent verifier checks ea6009a in the worktree `../CajaTrujillo-worktrees/verify-t1`.
- **L8** (2026-12-03, verifier on ea6009a): S1, S2 and S3 met, with one blocker: signing out left the previous user's cached `/me` and the `cauce.*` localStorage data. Advisories: an unknown role failed open, the error state had no sign-out, and `from` accepted `//host`.
  - Fixed in one correction batch by the parent. `AuthProvider` clears the React Query cache and the `cauce.*` keys when the user changes. Unknown roles are read-only. The profile error state offers "Cerrar sesión". The login destination rejects `//`.
  - RED: 4 of 5 failing in `app/layouts/CerrarSesion.test.tsx`. GREEN: 5 of 5; `src/app` + auth + lib: 20 tests.
- **L9** (2026-12-03, T2 writer, checked by the parent):
  - The `@repo/ui` evidence components were replaced by `features/evidence/components/*` in the new design.
  - The viewer (`soloLectura`) sees the evidence but cannot upload, correct or confirm.
  - The old per-day bar chart became a table: its `--series-*` CSS variables are gone.
  - Two fixes were outside T2's surface, so the parent made them: the asesor's "Evidencias por revisar" now counts real documents in their demo portfolio, and the header's info panel no longer says evidence lives in the browser.
- **L10** (2026-12-03, T3 writer, checked by the parent):
  - Write forms are gated by `soloLectura` in the UI. Inference stays available to the viewer because it only reads a model.
  - Old ML components were rewritten in place; shared pieces are in `features/laboratorio/`.
  - Seam check (`turbo run lint check-types test build --filter=@repo/web --force`): 6/6 tasks, 79 tests.
  - Chrome check as the asesor, against the real API:
    - the nav shows "Laboratorio ML";
    - in Gestiones → Evidencias, a document upload went through OCR with devlum and showed the extracted boleta, and a photo upload was stored.
  - One unexpected full-page reload during the first upload did not reproduce; it coincided with T3 rewriting `router.tsx` under the running Vite dev server.
- **L11** (2026-12-03, T4 writer, checked by the parent):
  - The e2e mobile specs found a T1 regression: at 390 px the header user menu (email) made the page 412 px wide.
  - The parent fixed it in `MenuUsuario.tsx`: below `sm` it shows an icon, keeps the email as the button's `aria-label`, and hides the read-only badge.
  - After the fix: e2e 27/27, and `turbo run lint check-types test build --filter=@repo/web --filter=@repo/e2e --force` 8/8.
  - The "gestión completa" e2e no longer uploads a file, because evidence now goes to the shared remote API.
