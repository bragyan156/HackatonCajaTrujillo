# Migrations

The Supabase CLI owns the schema. SQL files in `supabase/migrations/` are the source of truth. Never use ORM auto-create (`create_all`).

## Create

```bash
supabase migration new <descriptive_name>
```

Edit the generated file in `supabase/migrations/`. Rules for every table: UUID primary key, `created_at`/`updated_at`, `enable row level security`, and policies. The `datasets` bucket and its storage policies come from a migration (`insert into storage.buckets ...`).

## Apply and verify locally

```bash
supabase db reset     # recreates the local database, applies every migration, runs seed.sql
supabase db lint
```

After `db reset`, confirm the bucket exists:
`psql postgresql://postgres:postgres@127.0.0.1:54322/postgres -c "select id from storage.buckets"`.

## Rules

- Never edit a migration that was already merged; add a new one.
- Keep the SQLAlchemy models in `packages/core` in sync with the migration by hand; run the integration tests (`pnpm test:integration`) to catch drift.
- CI starts Supabase, applies all migrations, lints the schema, and checks that the `datasets` bucket exists.
