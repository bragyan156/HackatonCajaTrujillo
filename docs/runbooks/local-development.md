# Local development

## First time

```bash
pnpm i
uv sync
cp .env.example .env
supabase start
```

1. Paste the keys from `supabase status` into `.env` (`SUPABASE_SERVICE_ROLE_KEY`, `VITE_SUPABASE_ANON_KEY`, and `SUPABASE_JWT_SECRET` if your CLI shows one; leave it empty to verify tokens through JWKS).
2. Generate a Fernet key for `CREDENTIALS_ENCRYPTION_KEY`:
   `uv run python -c "from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())"`
3. Apply migrations and create the `datasets` bucket: `supabase db reset`.

## Daily

```bash
supabase start                                          # if not running
docker compose -f docker-compose.dev.yml up redis worker
pnpm dev                                                # api + web (turbo, persistent)
```

- Web: <http://localhost:5173>. API: <http://localhost:8000> (`/health`, `/openapi.json`).
- Supabase Studio and the local keys: `supabase status`.
- To run the API in Docker instead of on the host: `docker compose -f docker-compose.dev.yml up api redis worker`. Containers reach Supabase through `host.docker.internal`.

## Checks before pushing

```bash
pnpm turbo run lint check-types test build
```

Integration tests need the local database: `pnpm test:integration`. E2E needs the full stack: `pnpm test:e2e`.

## Stop

`supabase stop` and `docker compose -f docker-compose.dev.yml down`.
