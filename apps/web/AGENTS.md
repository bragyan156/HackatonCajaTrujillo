# apps/web (@repo/web)

React 19 + Vite 8 + TypeScript 6, Tailwind 4, React Router (data router), TanStack Query 5, Zustand 5,
react-hook-form + zod 4, Supabase JS (auth only). UI: the CAUCE design (Spanish identifiers: `src/components`, `src/styles/tokens.css`, `src/app/layouts`). API types and client: `@repo/api-client`.

## Commands (run from the repository root with `pnpm --filter @repo/web <script>`)

| Script        | What it does                                                   |
| ------------- | -------------------------------------------------------------- |
| `dev`         | Vite dev server on :5173 (reads `VITE_*` from the root `.env`) |
| `build`       | `tsc --noEmit` then `vite build`                               |
| `lint`        | ESLint (flat config from `@repo/eslint-config/react`)          |
| `check-types` | `tsc --noEmit`                                                 |
| `test`        | Vitest + Testing Library + MSW (`vitest run`)                  |
| `preview`     | Serve the production build                                     |

## Layout

```
src/
  app/        App.tsx (providers + router), router.tsx (route table, exported for tests), sesion.tsx
              (`useSesion()`: mock profile from the real `/me` role, real email, `soloLectura`), layouts/
              (`RutaProtegida` guard, `LayoutInterno`, header with `MenuUsuario`)
  components/ shared CAUCE presentational components (Boton, Seccion, Estados, ...)
  styles/     tokens.css (Tailwind 4 `@theme`, dark only)
  features/<module>/{api,hooks,components,schemas,types.ts}
              modules: dataset (reference), job, source, extraction, cleaning, training,
              model_registry, inference, auth, evidence (photos + OCR). `laboratorio/` holds the shared
              pieces of the "Laboratorio ML" screens. Names mirror packages/core and apps/api.
              Demo modules (clima, escenarios, cartera, reportes figures) still read mock data from `lib/mock`.
  lib/        api-client.ts (typed client + Supabase token), supabase.ts, env.ts
  providers/  QueryClient and Auth/session providers
  stores/     Zustand stores for UI-only state (never server data)
  mocks/      MSW handlers + in-memory db for Contract C1 (used by tests)
```

## Conventions

- Container/presentational: containers (routes, `*-picker`) call hooks; components under `components/` take props only and
  compose the CAUCE components in `src/components` (`@repo/ui` is not used by this app).
- Each feature: `api/` fetchers use the typed client and `unwrap()` the `{ data }` envelope; `hooks/` hold TanStack Query
  hooks and a query-key factory (`datasetKeys.all/list/detail(id)/...`); `schemas/` hold zod form schemas.
- Types come only from `@repo/api-client` (`components['schemas']['DatasetOut']`), re-exported in each `types.ts`.
  Never import Python code, never hand-write DTOs.
- Supabase is for Auth only. All data and file access goes through FastAPI. Uploads: `POST /datasets/{id}/uploads`
  -> `PUT` the file to `signed_url` -> `POST /datasets/{id}/versions`. No service-role key in the web app.
- Long-running work returns 202 + `job_id`; poll with `useJob(id)` (2s interval until succeeded/failed).
- Only `VITE_API_URL`, `VITE_SUPABASE_URL`, `VITE_SUPABASE_ANON_KEY` are read (`src/lib/env.ts`).
- Tests: write the test first. Use `renderRoute(path, { session })` from `src/test/render.tsx` and extend the MSW handlers
  in `src/mocks/handlers.ts` when the contract changes. Unhandled requests fail the test.
- After the API changes run `pnpm generate:api` (regenerates `packages/api-client`) and fix type errors here.
