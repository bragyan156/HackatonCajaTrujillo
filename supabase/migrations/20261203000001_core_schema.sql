-- Core schema. This SQL is the source of truth: the ORM models in packages/core mirror it
-- and never call create_all. The API connects with the service role (bypasses RLS) and
-- enforces authorization in the application layer; RLS protects direct access.

-- ---------------------------------------------------------------------------
-- Shared helper: keep updated_at current.
-- ---------------------------------------------------------------------------
create or replace function public.set_updated_at()
returns trigger
language plpgsql
set search_path = ''
as $$
begin
  new.updated_at = now();
  return new;
end;
$$;

-- ---------------------------------------------------------------------------
-- user_roles: application roles (admin | analyst | viewer). No row means viewer.
-- ---------------------------------------------------------------------------
create table public.user_roles (
  user_id uuid primary key references auth.users (id) on delete cascade,
  role text not null default 'viewer' check (role in ('admin', 'analyst', 'viewer')),
  created_at timestamptz not null default now(),
  updated_at timestamptz not null default now()
);

-- ---------------------------------------------------------------------------
-- jobs: generic job tracking shared by extraction, cleaning, training, inference.
-- ---------------------------------------------------------------------------
create table public.jobs (
  id uuid primary key default gen_random_uuid(),
  type text not null check (type in ('extraction', 'cleaning', 'training', 'batch_inference')),
  status text not null default 'queued' check (status in ('queued', 'running', 'succeeded', 'failed')),
  progress integer not null default 0 check (progress between 0 and 100),
  logs text[] not null default '{}',
  error text,
  payload jsonb not null default '{}'::jsonb,
  result jsonb,
  created_by uuid references auth.users (id) on delete set null,
  created_at timestamptz not null default now(),
  updated_at timestamptz not null default now()
);
create index jobs_type_status_idx on public.jobs (type, status);
create index jobs_created_at_idx on public.jobs (created_at desc);

-- ---------------------------------------------------------------------------
-- sources: registered data sources. credentials_encrypted holds a Fernet token.
-- ---------------------------------------------------------------------------
create table public.sources (
  id uuid primary key default gen_random_uuid(),
  name text not null unique,
  type text not null check (type in ('api', 'file', 'database', 'scraping')),
  config jsonb not null default '{}'::jsonb,
  credentials_encrypted text,
  created_by uuid references auth.users (id) on delete set null,
  created_at timestamptz not null default now(),
  updated_at timestamptz not null default now()
);

-- ---------------------------------------------------------------------------
-- datasets and their immutable versions (raw -> cleaned -> features).
-- ---------------------------------------------------------------------------
create table public.datasets (
  id uuid primary key default gen_random_uuid(),
  name text not null unique,
  description text,
  created_by uuid references auth.users (id) on delete set null,
  created_at timestamptz not null default now(),
  updated_at timestamptz not null default now()
);

create table public.dataset_versions (
  id uuid primary key default gen_random_uuid(),
  dataset_id uuid not null references public.datasets (id) on delete cascade,
  version integer not null check (version >= 1),
  stage text not null default 'raw' check (stage in ('raw', 'cleaned', 'features')),
  parent_version_id uuid references public.dataset_versions (id) on delete set null,
  schema_snapshot jsonb not null,
  row_count bigint not null check (row_count >= 0),
  checksum text not null check (checksum ~ '^[0-9a-f]{64}$'),
  storage_path text not null,
  quality_report jsonb,
  created_at timestamptz not null default now(),
  updated_at timestamptz not null default now(),
  unique (dataset_id, version)
);
create index dataset_versions_dataset_idx on public.dataset_versions (dataset_id, version desc);

-- ---------------------------------------------------------------------------
-- extraction_runs: pull raw data from a source into raw/{dataset_id}/{run_id}.parquet.
-- ---------------------------------------------------------------------------
create table public.extraction_runs (
  id uuid primary key default gen_random_uuid(),
  source_id uuid not null references public.sources (id) on delete cascade,
  dataset_id uuid not null references public.datasets (id) on delete cascade,
  job_id uuid references public.jobs (id) on delete set null,
  dataset_version_id uuid references public.dataset_versions (id) on delete set null,
  status text not null default 'queued' check (status in ('queued', 'running', 'succeeded', 'failed')),
  row_count bigint check (row_count >= 0),
  error text,
  started_at timestamptz,
  finished_at timestamptz,
  created_by uuid references auth.users (id) on delete set null,
  created_at timestamptz not null default now(),
  updated_at timestamptz not null default now()
);
create index extraction_runs_dataset_idx on public.extraction_runs (dataset_id);

-- ---------------------------------------------------------------------------
-- cleaning: declarative pipelines (ordered steps) and their runs.
-- ---------------------------------------------------------------------------
create table public.cleaning_pipelines (
  id uuid primary key default gen_random_uuid(),
  name text not null,
  dataset_id uuid not null references public.datasets (id) on delete cascade,
  steps jsonb not null default '[]'::jsonb,
  created_by uuid references auth.users (id) on delete set null,
  created_at timestamptz not null default now(),
  updated_at timestamptz not null default now(),
  unique (dataset_id, name)
);

create table public.cleaning_runs (
  id uuid primary key default gen_random_uuid(),
  pipeline_id uuid not null references public.cleaning_pipelines (id) on delete cascade,
  input_version_id uuid not null references public.dataset_versions (id) on delete cascade,
  output_version_id uuid references public.dataset_versions (id) on delete set null,
  job_id uuid references public.jobs (id) on delete set null,
  status text not null default 'queued' check (status in ('queued', 'running', 'succeeded', 'failed')),
  quality_report jsonb,
  error text,
  created_by uuid references auth.users (id) on delete set null,
  created_at timestamptz not null default now(),
  updated_at timestamptz not null default now()
);
create index cleaning_runs_pipeline_idx on public.cleaning_runs (pipeline_id);

-- ---------------------------------------------------------------------------
-- training_jobs: dataset version + algorithm + hyperparameters -> model version + metrics.
-- ---------------------------------------------------------------------------
create table public.training_jobs (
  id uuid primary key default gen_random_uuid(),
  dataset_version_id uuid not null references public.dataset_versions (id) on delete cascade,
  target_column text not null,
  algorithm text not null check (algorithm in ('random_forest', 'logistic_regression', 'linear_regression')),
  hyperparameters jsonb not null default '{}'::jsonb,
  job_id uuid references public.jobs (id) on delete set null,
  status text not null default 'queued' check (status in ('queued', 'running', 'succeeded', 'failed')),
  metrics jsonb,
  error text,
  created_by uuid references auth.users (id) on delete set null,
  created_at timestamptz not null default now(),
  updated_at timestamptz not null default now()
);
create index training_jobs_dataset_version_idx on public.training_jobs (dataset_version_id);

-- ---------------------------------------------------------------------------
-- model registry. Artifacts live at models/{model_id}/{version}/model.joblib in the bucket.
-- ---------------------------------------------------------------------------
create table public.models (
  id uuid primary key default gen_random_uuid(),
  name text not null unique,
  description text,
  created_by uuid references auth.users (id) on delete set null,
  created_at timestamptz not null default now(),
  updated_at timestamptz not null default now()
);

create table public.model_versions (
  id uuid primary key default gen_random_uuid(),
  model_id uuid not null references public.models (id) on delete cascade,
  version integer not null check (version >= 1),
  stage text not null default 'staging' check (stage in ('staging', 'production', 'archived')),
  algorithm text not null,
  training_job_id uuid references public.training_jobs (id) on delete set null,
  dataset_version_id uuid references public.dataset_versions (id) on delete set null,
  metrics jsonb not null default '{}'::jsonb,
  artifact_path text not null,
  created_at timestamptz not null default now(),
  updated_at timestamptz not null default now(),
  unique (model_id, version)
);
-- At most one production version per model.
create unique index model_versions_one_production_idx
  on public.model_versions (model_id) where stage = 'production';

-- ---------------------------------------------------------------------------
-- predictions_batches: batch inference runs over a dataset version.
-- ---------------------------------------------------------------------------
create table public.predictions_batches (
  id uuid primary key default gen_random_uuid(),
  model_version_id uuid not null references public.model_versions (id) on delete cascade,
  dataset_version_id uuid not null references public.dataset_versions (id) on delete cascade,
  job_id uuid references public.jobs (id) on delete set null,
  status text not null default 'queued' check (status in ('queued', 'running', 'succeeded', 'failed')),
  output_path text,
  row_count bigint check (row_count >= 0),
  error text,
  created_by uuid references auth.users (id) on delete set null,
  created_at timestamptz not null default now(),
  updated_at timestamptz not null default now()
);

-- ---------------------------------------------------------------------------
-- updated_at triggers on every table.
-- ---------------------------------------------------------------------------
do $$
declare
  t text;
begin
  foreach t in array array[
    'user_roles', 'jobs', 'sources', 'datasets', 'dataset_versions', 'extraction_runs',
    'cleaning_pipelines', 'cleaning_runs', 'training_jobs', 'models', 'model_versions',
    'predictions_batches'
  ]
  loop
    execute format(
      'create trigger set_updated_at before update on public.%I
         for each row execute function public.set_updated_at()', t);
  end loop;
end;
$$;

-- ---------------------------------------------------------------------------
-- Row level security. Authenticated users may read; only the service role writes
-- (it bypasses RLS, so no write policy exists for anyone else).
-- ---------------------------------------------------------------------------
do $$
declare
  t text;
begin
  foreach t in array array[
    'jobs', 'sources', 'datasets', 'dataset_versions', 'extraction_runs',
    'cleaning_pipelines', 'cleaning_runs', 'training_jobs', 'models', 'model_versions',
    'predictions_batches'
  ]
  loop
    execute format('alter table public.%I enable row level security', t);
    execute format(
      'create policy "authenticated can read" on public.%I for select to authenticated using (true)', t);
  end loop;
end;
$$;

alter table public.user_roles enable row level security;
create policy "users read their own role" on public.user_roles
  for select to authenticated using (user_id = (select auth.uid()));

-- Never expose credentials to direct (non service role) reads.
revoke select on public.sources from anon, authenticated;
grant select (id, name, type, config, created_by, created_at, updated_at)
  on public.sources to authenticated;
