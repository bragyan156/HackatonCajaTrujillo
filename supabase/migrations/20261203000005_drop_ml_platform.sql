-- The platform no longer trains or runs ML models: they are deployed outside and consumed
-- through an API. Drop the ML-platform tables (children first) and keep only the
-- 'image_extraction' job type, which the evidence module still uses.
-- Dropping a table also removes its indexes, triggers and RLS policies.

drop table if exists public.predictions_batches;
drop table if exists public.model_versions;
drop table if exists public.models;
drop table if exists public.training_jobs;
drop table if exists public.cleaning_runs;
drop table if exists public.cleaning_pipelines;
drop table if exists public.extraction_runs;
drop table if exists public.dataset_versions;
drop table if exists public.datasets;
drop table if exists public.sources;

-- Jobs of the removed ML flows are meaningless now; evidence extraction jobs are kept.
delete from public.jobs where type <> 'image_extraction';

alter table public.jobs drop constraint if exists jobs_type_check;
alter table public.jobs add constraint jobs_type_check check (type in ('image_extraction'));
