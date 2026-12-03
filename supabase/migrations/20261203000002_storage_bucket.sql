-- Private bucket for datasets, models and reports.
-- Object prefixes: raw/, clean/, features/, models/, reports/.
insert into storage.buckets (id, name, public, file_size_limit)
values ('datasets', 'datasets', false, 52428800)
on conflict (id) do nothing;

-- The API uploads, downloads and signs URLs with the service role. Signed upload URLs carry
-- their own token, so browsers never need a policy. No anon or authenticated access.
create policy "service role full access to datasets bucket"
  on storage.objects
  for all
  to service_role
  using (bucket_id = 'datasets')
  with check (bucket_id = 'datasets');
