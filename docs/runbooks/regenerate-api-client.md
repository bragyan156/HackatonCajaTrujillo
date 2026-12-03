# Regenerate the API client

`packages/api-client` holds TypeScript types generated from the FastAPI OpenAPI schema. The frontend uses these types and never imports Python.

## When

After any change to API routes, request/response schemas, or error models.

## How

```bash
pnpm generate:api
```

This runs the `generate:api` turbo task: the API exports its OpenAPI schema without a running server (`uv run --package api python -m api.openapi_export <path>`), then `openapi-typescript` writes `src/schema.ts`. Commit `openapi.json` and `src/schema.ts` so a clean clone builds without Python.

## Verify

```bash
git diff packages/api-client
pnpm turbo run check-types
```

CI runs `pnpm turbo run generate:api` followed by `git diff --exit-code packages/api-client` and fails if the committed files are stale.
