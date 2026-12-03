-- ---------------------------------------------------------------------------
-- evidence: images advisors upload for a client.
--   kind 'photo'    : visual evidence, only stored.
--   kind 'document' : receipt, invoice or handwritten notebook whose data is extracted
--                     by an 'image_extraction' job, reviewed, then confirmed.
-- Images live in the private bucket under evidence/uploads/.
-- ---------------------------------------------------------------------------

-- A new job type for the extraction. Existing rows keep valid types, so no data changes.
alter table public.jobs drop constraint jobs_type_check;
alter table public.jobs add constraint jobs_type_check check (
  type in ('extraction', 'cleaning', 'training', 'batch_inference', 'image_extraction')
);

create table public.evidence (
  id uuid primary key default gen_random_uuid(),
  kind text not null check (kind in ('photo', 'document')),
  status text not null check (
    status in ('stored', 'queued', 'extracting', 'needs_review', 'failed', 'confirmed')
  ),
  client_code text not null check (char_length(client_code) between 1 and 64),
  description text,
  storage_path text not null unique,
  content_type text not null check (content_type in ('image/jpeg', 'image/png', 'image/webp')),
  job_id uuid references public.jobs (id) on delete set null,
  -- ExtractedData as JSON; amounts are decimal strings.
  extraction jsonb,
  error text,
  created_by uuid references auth.users (id) on delete set null,
  reviewed_by uuid references auth.users (id) on delete set null,
  confirmed_at timestamptz,
  created_at timestamptz not null default now(),
  updated_at timestamptz not null default now(),
  check (kind = 'document' or (status = 'stored' and job_id is null and extraction is null)),
  check (status <> 'confirmed' or (extraction is not null and confirmed_at is not null))
);
create index evidence_client_created_idx on public.evidence (client_code, created_at desc);
create index evidence_created_at_idx on public.evidence (created_at desc);
create index evidence_job_id_idx on public.evidence (job_id);

create trigger set_updated_at before update on public.evidence
  for each row execute function public.set_updated_at();

-- Authenticated users may read; only the service role (api/worker) writes.
alter table public.evidence enable row level security;
create policy "authenticated can read" on public.evidence
  for select to authenticated using (true);
