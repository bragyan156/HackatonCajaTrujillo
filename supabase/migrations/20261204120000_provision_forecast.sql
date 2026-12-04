-- ===========================================================================
-- Provision forecast in the database, so the API reads the model output from Postgres
-- instead of the parquet files the worker writes (data/predictions/provisiones/<YYYY-MM>/).
--
-- One run per last data month (data_until). Each table mirrors one file of the run:
--   pronostico_provision_corrida   <- resumen.json            (run and window totals)
--   pronostico_provision_credito   <- pronostico_credito      (credit x window, 1..6 months)
--   pronostico_provision_zona      <- pronostico_zona         (district x window)
--   pronostico_provision_zona_mes  <- pronostico_zona_mes     (district x month)
-- A run is a snapshot of what the model saw: names, codes and balances are copied as the
-- model used them, so a later edit of a client never rewrites a past forecast.
--
-- Also adds the portfolio codes the API and the web already use (AG-0101, AS-0101-01) and
-- the business premises type, which the schema did not keep.
-- ===========================================================================

alter table public.agencias add column codigo_agencia text unique;
alter table public.asesores add column codigo_asesor text unique;
alter table public.clientes add column tipo_local varchar(20) check (
  tipo_local in ('ambulante', 'puesto_mercado', 'propio', 'alquilado', 'sin_local', 'no_aplica')
);

create table public.pronostico_provision_corrida (
  data_until public.periodo_mes primary key,
  generated_at text not null,
  max_months smallint not null check (max_months between 1 and 12),
  -- [{"meses": 1, "periodo_desde": "2026-01", ..., "gasto_por_estado": {...}}, ...]
  ventanas jsonb not null check (jsonb_typeof(ventanas) = 'array'),
  notas jsonb not null default '[]'::jsonb check (jsonb_typeof(notas) = 'array'),
  created_at timestamptz not null default now()
);

create table public.pronostico_provision_credito (
  data_until public.periodo_mes not null
    references public.pronostico_provision_corrida (data_until) on delete cascade,
  meses smallint not null check (meses between 1 and 12),
  credito_id uuid not null references public.creditos (credito_id) on delete cascade,
  periodo_hasta public.periodo_mes not null,
  codigo_credito text not null,
  codigo_cliente text not null,
  nombre_cliente text not null,
  codigo_asesor text not null,
  codigo_agencia text not null,
  ubigeo public.codigo_ubigeo not null references public.distritos (ubigeo),
  departamento text not null,
  provincia text not null,
  distrito text not null,
  tipo_credito text not null,
  rubro_actividad text not null,
  estado_climatico text not null check (estado_climatico in ('critico', 'alto', 'medio', 'bajo')),
  prob_clima_max double precision not null check (prob_clima_max between 0 and 1),
  saldo_capital double precision not null,
  sk_sin_garantia double precision not null,
  sk_gar_preferida double precision not null,
  sk_gar_muy_rapida double precision not null,
  sk_gar_autoliquidable double precision not null,
  dias_atraso_actual integer not null,
  categoria_actual text not null,
  tramo_probable text not null,
  dias_atraso_esperados double precision not null,
  categoria_esperada text not null,
  prob_deterioro double precision not null check (prob_deterioro between 0 and 1),
  afectado boolean not null,
  provision_constituida double precision not null,
  provision_requerida_esperada double precision not null,
  gasto_provisiones_esperado double precision not null,
  -- P(bucket of days past due), in the order of the 7 SBS buckets (0, 1-8, ..., >365).
  prob_tramos double precision[] not null,
  created_at timestamptz not null default now(),
  primary key (data_until, meses, credito_id)
);
create index pronostico_provision_credito_cliente_idx
  on public.pronostico_provision_credito (data_until, codigo_cliente);

create table public.pronostico_provision_zona (
  data_until public.periodo_mes not null
    references public.pronostico_provision_corrida (data_until) on delete cascade,
  meses smallint not null check (meses between 1 and 12),
  ubigeo public.codigo_ubigeo not null references public.distritos (ubigeo),
  periodo_desde public.periodo_mes not null,
  periodo_hasta public.periodo_mes not null,
  departamento text not null,
  provincia text not null,
  distrito text not null,
  latitud double precision,
  longitud double precision,
  prob_max double precision not null check (prob_max between 0 and 1),
  prob_alguna double precision not null check (prob_alguna between 0 and 1),
  mes_pico public.periodo_mes not null,
  estado text not null check (estado in ('critico', 'alto', 'medio', 'bajo')),
  meses_alerta smallint not null check (meses_alerta >= 0),
  clientes integer not null check (clientes >= 0),
  creditos integer not null check (creditos >= 0),
  clientes_afectados integer not null check (clientes_afectados >= 0),
  saldo_capital double precision not null,
  provision_constituida double precision not null,
  provision_requerida_esperada double precision not null,
  gasto_provisiones_esperado double precision not null,
  created_at timestamptz not null default now(),
  primary key (data_until, meses, ubigeo)
);

create table public.pronostico_provision_zona_mes (
  data_until public.periodo_mes not null
    references public.pronostico_provision_corrida (data_until) on delete cascade,
  ubigeo public.codigo_ubigeo not null references public.distritos (ubigeo),
  periodo public.periodo_mes not null,
  horizonte smallint not null check (horizonte between 1 and 12),
  probabilidad double precision not null check (probabilidad between 0 and 1),
  estado text not null check (estado in ('critico', 'alto', 'medio', 'bajo')),
  created_at timestamptz not null default now(),
  primary key (data_until, ubigeo, periodo)
);

-- Credit forecasts carry client names and balances: only the service role (the API).
-- District forecasts are reference data, like clima_distrito_mensual.
alter table public.pronostico_provision_corrida enable row level security;
alter table public.pronostico_provision_credito enable row level security;
alter table public.pronostico_provision_zona enable row level security;
alter table public.pronostico_provision_zona_mes enable row level security;
create policy "authenticated can read" on public.pronostico_provision_zona
  for select to authenticated using (true);
create policy "authenticated can read" on public.pronostico_provision_zona_mes
  for select to authenticated using (true);
