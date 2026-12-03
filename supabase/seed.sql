-- Local development seed. Runs after migrations on `supabase db reset`.
insert into public.datasets (name, description)
values ('demo-sales', 'Seed dataset for local development')
on conflict (name) do nothing;
