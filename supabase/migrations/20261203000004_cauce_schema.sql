-- ===========================================================================
-- CAUCE operational schema: clients, loans, monthly payments, external debt,
-- interventions, advisors, district climate, risk scores, alerts and audit.
-- Source: desafios/informe_datos_cliente.md (entities, names verbatim) and
-- desafios/CAUCE_modulos.md (what the advisor and manager modules read).
--
-- Crossing keys with the climate data: ubigeo (6-digit district, leading zeros kept)
-- and periodo (YYYY-MM). Both are domains, so every table validates them the same way.
--
-- Access: the API connects with the service role (bypasses RLS) and authorizes in the
-- application. Client and loan data have RLS on and no policy: nobody reads them through
-- PostgREST. Catalogs and district climate are readable by authenticated users.
-- ===========================================================================

create domain public.codigo_ubigeo as char(6)
  check (value ~ '^[0-9]{6}$');

create domain public.periodo_mes as char(7)
  check (value ~ '^[0-9]{4}-(0[1-9]|1[0-2])$');

-- First day of a periodo, for month arithmetic (t+1, t+2, last 3 months).
create or replace function public.periodo_a_fecha(p public.periodo_mes)
returns date
language sql
immutable
set search_path = ''
as $$
  select to_date(p || '-01', 'YYYY-MM-DD');
$$;

-- ---------------------------------------------------------------------------
-- Catalogs
-- ---------------------------------------------------------------------------

-- Districts with their structural risk (CENEPRED). Load the full INEI catalog before
-- clients from other provinces; the Trujillo province is seeded below.
create table public.distritos (
  ubigeo public.codigo_ubigeo primary key,
  nombre text not null,
  provincia text not null,
  departamento text not null,
  latitud numeric(9, 6) check (latitud between -90 and 90),
  longitud numeric(9, 6) check (longitud between -180 and 180),
  inund_riesgo_nivel smallint check (inund_riesgo_nivel between 1 and 5),
  mm_riesgo_nivel smallint check (mm_riesgo_nivel between 1 and 5),
  vias_km numeric(10, 2) check (vias_km >= 0),
  updated_at timestamptz not null default now()
);

-- Monthly climate per district: Model 1 output and the lagged inputs Model 2 uses.
create table public.clima_distrito_mensual (
  ubigeo public.codigo_ubigeo not null references public.distritos (ubigeo) on update cascade,
  periodo public.periodo_mes not null,
  prob_emergencia_climatica numeric(5, 4) check (prob_emergencia_climatica between 0 and 1),
  lluvia_anom_lag1_mm numeric(8, 2),
  lluvia_3m_mm numeric(8, 2) check (lluvia_3m_mm >= 0),
  icen_lag1 numeric(5, 2),
  nino_costero boolean,
  fuente text,
  updated_at timestamptz not null default now(),
  primary key (ubigeo, periodo)
);
create index clima_distrito_mensual_periodo_idx on public.clima_distrito_mensual (periodo);

-- Climate sensitivity per economic activity (1 = low, 5 = high).
create table public.catalogo_rubros (
  rubro_actividad varchar(60) primary key,
  sector_economico varchar(40) not null check (
    sector_economico in (
      'agricultura', 'comercio', 'transporte', 'servicios', 'manufactura', 'construccion'
    )
  ),
  sensibilidad_lluvia_inund smallint not null check (sensibilidad_lluvia_inund between 1 and 5),
  sensibilidad_bloqueo_vias smallint not null check (sensibilidad_bloqueo_vias between 1 and 5),
  sensibilidad_sequia smallint not null check (sensibilidad_sequia between 1 and 5),
  dependencia_climatica_max smallint generated always as (
    greatest(sensibilidad_lluvia_inund, sensibilidad_bloqueo_vias, sensibilidad_sequia)
  ) stored,
  -- Lets clientes check that its sector matches the activity's sector.
  unique (rubro_actividad, sector_economico)
);

-- Minimum provision rates (SBS Res. 11356-2008, ch. III) by category and guarantee.
-- 'normal' is the generic rate; provision_sbs() applies 0.7 % to mortgages.
create table public.tasas_provision_sbs (
  calificacion_sbs text not null check (
    calificacion_sbs in ('normal', 'cpp', 'deficiente', 'dudoso', 'perdida')
  ),
  tipo_garantia_sbs text not null check (
    tipo_garantia_sbs in ('sin_garantia', 'preferida', 'muy_rapida_realizacion', 'autoliquidable')
  ),
  tasa numeric(6, 4) not null check (tasa between 0 and 1),
  primary key (calificacion_sbs, tipo_garantia_sbs)
);

-- ---------------------------------------------------------------------------
-- Commercial structure (agencias_asesores in the report, normalized in two tables)
-- ---------------------------------------------------------------------------
create table public.agencias (
  agencia_id uuid primary key default gen_random_uuid(),
  agencia_nombre varchar(80) not null unique,
  ubigeo_agencia public.codigo_ubigeo not null references public.distritos (ubigeo),
  created_at timestamptz not null default now(),
  updated_at timestamptz not null default now()
);

create table public.asesores (
  asesor_id uuid primary key default gen_random_uuid(),
  agencia_id uuid not null references public.agencias (agencia_id),
  nombre text not null,
  -- The login of the advisor, so the API can scope "my portfolio".
  user_id uuid unique references auth.users (id) on delete set null,
  activo boolean not null default true,
  created_at timestamptz not null default now(),
  updated_at timestamptz not null default now()
);
create index asesores_agencia_idx on public.asesores (agencia_id);

-- ---------------------------------------------------------------------------
-- clientes: profile, location and activity. codigo_cliente and nombre are operational
-- only (the advisor's file); they never reach v_dataset_entrenamiento.
-- ---------------------------------------------------------------------------
create table public.clientes (
  cliente_id uuid primary key default gen_random_uuid(),
  codigo_cliente text not null unique check (char_length(codigo_cliente) between 1 and 64),
  nombre text,
  tipo_persona varchar(20) not null check (
    tipo_persona in ('natural_con_negocio', 'natural_dependiente', 'juridica')
  ),
  fuente_ingreso_persona varchar(30) not null check (
    fuente_ingreso_persona in (
      'negocio_propio', 'dependiente_privado', 'dependiente_publico', 'oficio_independiente'
    )
  ),
  ciiu_codigo varchar(10),
  sector_economico varchar(40) not null,
  rubro_actividad varchar(60) not null,
  segmento_comercial varchar(30) not null check (
    segmento_comercial in ('microempresa', 'pequena_empresa', 'consumo')
  ),
  ubigeo public.codigo_ubigeo not null references public.distritos (ubigeo) on update cascade,
  latitud numeric(9, 6) check (latitud between -90 and 90),
  longitud numeric(9, 6) check (longitud between -180 and 180),
  antiguedad_negocio_meses integer not null default 0 check (antiguedad_negocio_meses >= 0),
  antiguedad_cliente_meses integer not null default 0 check (antiguedad_cliente_meses >= 0),
  canal_contacto varchar(20) check (canal_contacto in ('whatsapp', 'sms', 'llamada')),
  agencia_id uuid references public.agencias (agencia_id),
  asesor_id uuid references public.asesores (asesor_id),
  created_at timestamptz not null default now(),
  updated_at timestamptz not null default now(),
  foreign key (rubro_actividad, sector_economico)
    references public.catalogo_rubros (rubro_actividad, sector_economico) on update cascade
);
create index clientes_asesor_idx on public.clientes (asesor_id);
create index clientes_agencia_idx on public.clientes (agencia_id);
create index clientes_ubigeo_idx on public.clientes (ubigeo);
create index clientes_rubro_idx on public.clientes (rubro_actividad);

-- ---------------------------------------------------------------------------
-- creditos: loans, guarantees and SBS state.
-- ---------------------------------------------------------------------------
create table public.creditos (
  credito_id uuid primary key default gen_random_uuid(),
  cliente_id uuid not null references public.clientes (cliente_id),
  tipo_credito_sbs varchar(30) not null check (
    tipo_credito_sbs in (
      'microempresa', 'pequena_empresa', 'mediana_empresa', 'consumo_no_revolvente',
      'consumo_revolvente', 'hipotecario'
    )
  ),
  producto varchar(40) not null check (
    producto in ('capital_trabajo', 'activo_fijo', 'campana', 'personal')
  ),
  moneda char(3) not null default 'PEN' check (moneda in ('PEN', 'USD')),
  monto_desembolsado numeric(14, 2) not null check (monto_desembolsado > 0),
  saldo_capital numeric(14, 2) not null check (saldo_capital >= 0),
  cuota_mensual numeric(12, 2) not null check (cuota_mensual >= 0),
  tasa_interes_tea numeric(6, 4) not null check (tasa_interes_tea >= 0),
  plazo_meses integer not null check (plazo_meses > 0),
  cuotas_pagadas integer not null default 0 check (cuotas_pagadas >= 0),
  tipo_garantia_sbs varchar(25) not null default 'sin_garantia' check (
    tipo_garantia_sbs in ('sin_garantia', 'preferida', 'muy_rapida_realizacion', 'autoliquidable')
  ),
  valor_garantia numeric(14, 2) not null default 0 check (valor_garantia >= 0),
  fecha_desembolso date not null,
  fecha_vencimiento date not null,
  estado_credito varchar(25) not null default 'vigente' check (
    estado_credito in ('vigente', 'vencido', 'judicial', 'cancelado', 'castigado')
  ),
  es_reprogramado boolean not null default false,
  es_refinanciado boolean not null default false,
  en_periodo_gracia boolean not null default false,
  num_reprogramaciones smallint not null default 0 check (num_reprogramaciones >= 0),
  modalidad_apoyo varchar(20) not null default 'ninguno' check (
    modalidad_apoyo in ('ninguno', 'general_sbs', 'evaluacion_individual')
  ),
  fecha_ultimo_apoyo date,
  created_at timestamptz not null default now(),
  updated_at timestamptz not null default now(),
  check (fecha_vencimiento >= fecha_desembolso),
  check (cuotas_pagadas <= plazo_meses),
  check (modalidad_apoyo = 'ninguno' or fecha_ultimo_apoyo is not null),
  -- Lets intervenciones_cauce check that a loan belongs to the client it names.
  unique (credito_id, cliente_id)
);
create index creditos_cliente_idx on public.creditos (cliente_id);
create index creditos_estado_idx on public.creditos (estado_credito);

-- ---------------------------------------------------------------------------
-- historial_pagos_mensual: one row per loan and month.
-- ---------------------------------------------------------------------------
create table public.historial_pagos_mensual (
  credito_id uuid not null references public.creditos (credito_id) on delete cascade,
  periodo public.periodo_mes not null,
  saldo_cierre_mes numeric(14, 2) not null check (saldo_cierre_mes >= 0),
  monto_exigible_mes numeric(12, 2) not null check (monto_exigible_mes >= 0),
  monto_pagado_mes numeric(12, 2) not null check (monto_pagado_mes >= 0),
  -- Paid something, but less than what was due: early sign of illiquidity.
  pago_parcial_flag boolean generated always as (
    monto_pagado_mes > 0 and monto_pagado_mes < monto_exigible_mes
  ) stored,
  dias_atraso integer not null default 0 check (dias_atraso >= 0),
  ventas_mensuales_est numeric(14, 2) check (ventas_mensuales_est >= 0),
  -- May be negative: the business does not cover its own expenses.
  excedente_neto_mensual numeric(14, 2),
  calificacion_sbs varchar(15) not null check (
    calificacion_sbs in ('normal', 'cpp', 'deficiente', 'dudoso', 'perdida')
  ),
  provision_estimada numeric(14, 2) not null default 0 check (provision_estimada >= 0),
  created_at timestamptz not null default now(),
  primary key (credito_id, periodo)
);
create index historial_pagos_mensual_periodo_idx on public.historial_pagos_mensual (periodo);

-- ---------------------------------------------------------------------------
-- endeudamiento_externo: the client in the whole financial system (RCD), per month.
-- ---------------------------------------------------------------------------
create table public.endeudamiento_externo (
  cliente_id uuid not null references public.clientes (cliente_id) on delete cascade,
  periodo public.periodo_mes not null,
  num_entidades_sf integer not null default 0 check (num_entidades_sf >= 0),
  deuda_total_sf numeric(14, 2) not null default 0 check (deuda_total_sf >= 0),
  deuda_vencida_sf numeric(14, 2) not null default 0 check (deuda_vencida_sf >= 0),
  nuevos_creditos_3m integer not null default 0 check (nuevos_creditos_3m >= 0),
  peor_calificacion_sf varchar(15) check (
    peor_calificacion_sf in ('normal', 'cpp', 'deficiente', 'dudoso', 'perdida')
  ),
  created_at timestamptz not null default now(),
  primary key (cliente_id, periodo),
  check (deuda_vencida_sf <= deuda_total_sf)
);

-- ---------------------------------------------------------------------------
-- intervenciones_cauce: preventive actions, the 3 verification levels and outcomes.
-- ---------------------------------------------------------------------------
create table public.intervenciones_cauce (
  intervencion_id uuid primary key default gen_random_uuid(),
  cliente_id uuid not null references public.clientes (cliente_id),
  credito_id uuid,
  asesor_id uuid references public.asesores (asesor_id),
  fecha_alerta timestamptz not null default now(),
  nivel_riesgo_asignado varchar(10) not null check (
    nivel_riesgo_asignado in ('verde', 'amarillo', 'naranja', 'rojo')
  ),
  -- 1 remote, 2 digital evidence, 3 field visit.
  nivel_verificacion smallint not null check (nivel_verificacion in (1, 2, 3)),
  tipo_accion varchar(30) not null check (
    tipo_accion in ('contacto_preventivo', 'visita', 'reprogramacion', 'refinanciacion')
  ),
  tiene_evidencia_digital boolean not null default false,
  estado_negocio varchar(20) check (
    estado_negocio in ('operativo', 'afectado_parcial', 'paralizado')
  ),
  compromiso_pago_fecha date,
  resultado varchar(25) not null default 'pendiente' check (
    resultado in ('pendiente', 'efectiva', 'recaida', 'sin_contacto')
  ),
  -- Module 4: scheduled and done visits, notes and recommendations.
  fecha_programada timestamptz,
  fecha_ejecucion timestamptz,
  observaciones text,
  created_at timestamptz not null default now(),
  updated_at timestamptz not null default now(),
  foreign key (credito_id, cliente_id) references public.creditos (credito_id, cliente_id)
);
create index intervenciones_cauce_cliente_idx on public.intervenciones_cauce (cliente_id);
create index intervenciones_cauce_asesor_idx on public.intervenciones_cauce (asesor_id, resultado);
create index intervenciones_cauce_fecha_idx on public.intervenciones_cauce (fecha_alerta desc);
create index intervenciones_cauce_credito_idx on public.intervenciones_cauce (credito_id);

-- Photos, videos, documents and sales notebooks of an intervention (level 2).
alter table public.evidence
  add column intervencion_id uuid references public.intervenciones_cauce (intervencion_id)
    on delete set null;
create index evidence_intervencion_idx on public.evidence (intervencion_id);

-- ---------------------------------------------------------------------------
-- evaluaciones_riesgo: model output per loan and month. The 4 colors are the decision
-- layer over the probability; factores explains the score (module 3).
-- ---------------------------------------------------------------------------
create table public.evaluaciones_riesgo (
  credito_id uuid not null references public.creditos (credito_id) on delete cascade,
  periodo public.periodo_mes not null,
  prob_deterioro_60d numeric(5, 4) not null check (prob_deterioro_60d between 0 and 1),
  prob_deterioro_30d numeric(5, 4) check (prob_deterioro_30d between 0 and 1),
  nivel_riesgo varchar(10) not null check (
    nivel_riesgo in ('verde', 'amarillo', 'naranja', 'rojo')
  ),
  perdida_esperada numeric(14, 2) check (perdida_esperada >= 0),
  -- [{"factor": "lluvia_anom_lag1_mm", "peso": 0.4, "valor": 85.2}, ...]
  factores jsonb not null default '[]'::jsonb check (jsonb_typeof(factores) = 'array'),
  modelo_version text not null,
  created_at timestamptz not null default now(),
  primary key (credito_id, periodo)
);
create index evaluaciones_riesgo_periodo_nivel_idx on public.evaluaciones_riesgo (periodo, nivel_riesgo);

-- ---------------------------------------------------------------------------
-- alertas: notifications and tasks (advisor module 6).
-- ---------------------------------------------------------------------------
create table public.alertas (
  alerta_id uuid primary key default gen_random_uuid(),
  tipo varchar(20) not null check (
    tipo in ('climatica', 'riesgo', 'compromiso', 'visita', 'recaida', 'seguimiento')
  ),
  nivel_riesgo varchar(10) check (nivel_riesgo in ('verde', 'amarillo', 'naranja', 'rojo')),
  titulo text not null,
  detalle text,
  asesor_id uuid references public.asesores (asesor_id) on delete cascade,
  cliente_id uuid references public.clientes (cliente_id) on delete cascade,
  credito_id uuid references public.creditos (credito_id) on delete cascade,
  intervencion_id uuid references public.intervenciones_cauce (intervencion_id) on delete cascade,
  ubigeo public.codigo_ubigeo references public.distritos (ubigeo),
  -- Reminders (visit, payment commitment) are due at this time.
  vence_at timestamptz,
  leida_at timestamptz,
  created_at timestamptz not null default now()
);
create index alertas_pendientes_idx on public.alertas (asesor_id, created_at desc)
  where leida_at is null;
create index alertas_cliente_idx on public.alertas (cliente_id);
create index alertas_credito_idx on public.alertas (credito_id);
create index alertas_intervencion_idx on public.alertas (intervencion_id);

-- ---------------------------------------------------------------------------
-- auditoria: who changed what (general "Trazabilidad"). The API sets the actor per
-- transaction with: select set_config('app.user_id', '<uuid>', true).
-- ---------------------------------------------------------------------------
create table public.auditoria (
  id bigint generated always as identity primary key,
  tabla text not null,
  operacion text not null check (operacion in ('INSERT', 'UPDATE', 'DELETE')),
  registro_id text not null,
  actor_id uuid,
  antes jsonb,
  despues jsonb,
  created_at timestamptz not null default now()
);
create index auditoria_registro_idx on public.auditoria (tabla, registro_id, id);

create or replace function public.registrar_auditoria()
returns trigger
language plpgsql
security definer
set search_path = ''
as $$
declare
  fila jsonb := case when tg_op = 'DELETE' then to_jsonb(old) else to_jsonb(new) end;
begin
  insert into public.auditoria (tabla, operacion, registro_id, actor_id, antes, despues)
  values (
    tg_table_name,
    tg_op,
    fila ->> tg_argv[0],
    coalesce(nullif(current_setting('app.user_id', true), '')::uuid, auth.uid()),
    case when tg_op <> 'INSERT' then to_jsonb(old) end,
    case when tg_op <> 'DELETE' then to_jsonb(new) end
  );
  return null;
end;
$$;

do $$
declare
  t record;
begin
  for t in
    select * from (values
      ('agencias', 'agencia_id'),
      ('asesores', 'asesor_id'),
      ('clientes', 'cliente_id'),
      ('creditos', 'credito_id'),
      ('intervenciones_cauce', 'intervencion_id')
    ) as v (tabla, pk)
  loop
    execute format(
      'create trigger auditar after insert or update or delete on public.%I
         for each row execute function public.registrar_auditoria(%L)', t.tabla, t.pk);
  end loop;
end;
$$;

-- updated_at on every table that has it.
do $$
declare
  t text;
begin
  foreach t in array array[
    'distritos', 'clima_distrito_mensual', 'agencias', 'asesores', 'clientes', 'creditos',
    'intervenciones_cauce'
  ]
  loop
    execute format(
      'create trigger set_updated_at before update on public.%I
         for each row execute function public.set_updated_at()', t);
  end loop;
end;
$$;

-- ---------------------------------------------------------------------------
-- SBS rules as functions, so provisions and categories can be recalculated.
-- ---------------------------------------------------------------------------

-- Category by days past due. Retail loans (micro, small, consumer): 8/30/60/120 days;
-- mortgages: 30/60/120/365. Medium companies are non-retail: the SBS rates them on cash
-- flow, so days past due (15/60/120/365) is only an approximation here.
-- NULL or negative days give NULL (unknown), never a category.
create or replace function public.calificacion_por_atraso(tipo_credito text, dias integer)
returns text
language sql
immutable
strict
set search_path = ''
as $$
  select case
    when dias < 0 then null
    when tipo_credito = 'hipotecario' then
      case when dias <= 30 then 'normal' when dias <= 60 then 'cpp'
           when dias <= 120 then 'deficiente' when dias <= 365 then 'dudoso' else 'perdida' end
    when tipo_credito = 'mediana_empresa' then
      case when dias <= 15 then 'normal' when dias <= 60 then 'cpp'
           when dias <= 120 then 'deficiente' when dias <= 365 then 'dudoso' else 'perdida' end
    else
      case when dias <= 8 then 'normal' when dias <= 30 then 'cpp'
           when dias <= 60 then 'deficiente' when dias <= 120 then 'dudoso' else 'perdida' end
  end;
$$;

-- Minimum provision: the part covered by the guarantee at the guarantee's rate, the rest
-- at the no-guarantee rate. Normal loans take the generic rate (0.7 % for mortgages).
-- Any NULL argument gives NULL; pass 0 for a loan without guarantee value.
create or replace function public.provision_sbs(
  tipo_credito text,
  calificacion text,
  tipo_garantia text,
  saldo numeric,
  valor_garantia numeric
)
returns numeric
language sql
stable
strict
set search_path = ''
as $$
  select round(
    case
      when calificacion = 'normal' then
        saldo * case when tipo_credito = 'hipotecario' then 0.007 else 0.01 end
      else
        least(coalesce(valor_garantia, 0), saldo) * (
          select tasa from public.tasas_provision_sbs
          where calificacion_sbs = calificacion and tipo_garantia_sbs = tipo_garantia
        )
        + greatest(saldo - coalesce(valor_garantia, 0), 0) * (
          select tasa from public.tasas_provision_sbs
          where calificacion_sbs = calificacion and tipo_garantia_sbs = 'sin_garantia'
        )
    end,
    2
  );
$$;

-- ---------------------------------------------------------------------------
-- Views (security_invoker: they never widen what the caller may read).
-- ---------------------------------------------------------------------------

-- Current portfolio: each loan with its latest month, latest score and minimum provision.
-- Feeds the advisor's panel and the manager's dashboard.
create view public.v_cartera_actual
with (security_invoker = true)
as
select
  cr.credito_id,
  cl.cliente_id,
  cl.codigo_cliente,
  cl.nombre,
  cl.asesor_id,
  a.nombre as asesor_nombre,
  cl.agencia_id,
  ag.agencia_nombre,
  cl.ubigeo,
  d.nombre as distrito,
  d.provincia,
  cl.latitud,
  cl.longitud,
  cl.sector_economico,
  cl.rubro_actividad,
  r.dependencia_climatica_max,
  cr.tipo_credito_sbs,
  cr.producto,
  cr.moneda,
  cr.estado_credito,
  cr.es_reprogramado,
  cr.es_refinanciado,
  cr.tipo_garantia_sbs,
  cr.valor_garantia,
  h.periodo,
  coalesce(h.saldo_cierre_mes, cr.saldo_capital) as saldo_capital,
  h.dias_atraso,
  h.calificacion_sbs,
  h.provision_estimada,
  public.provision_sbs(
    cr.tipo_credito_sbs,
    coalesce(h.calificacion_sbs, 'normal'),
    cr.tipo_garantia_sbs,
    coalesce(h.saldo_cierre_mes, cr.saldo_capital),
    cr.valor_garantia
  ) as provision_minima_sbs,
  ev.prob_deterioro_60d,
  ev.nivel_riesgo,
  ev.factores,
  ev.periodo as periodo_evaluacion
from public.creditos cr
join public.clientes cl on cl.cliente_id = cr.cliente_id
join public.catalogo_rubros r on r.rubro_actividad = cl.rubro_actividad
join public.distritos d on d.ubigeo = cl.ubigeo
left join public.asesores a on a.asesor_id = cl.asesor_id
left join public.agencias ag on ag.agencia_id = cl.agencia_id
left join lateral (
  select * from public.historial_pagos_mensual hp
  where hp.credito_id = cr.credito_id
  order by hp.periodo desc
  limit 1
) h on true
left join lateral (
  select * from public.evaluaciones_riesgo er
  where er.credito_id = cr.credito_id
  order by er.periodo desc
  limit 1
) ev on true;

-- Interventions with who, for whom and whether digital evidence exists (stored flag or
-- an evidence row linked to it).
create view public.v_intervenciones
with (security_invoker = true)
as
select
  i.*,
  cl.codigo_cliente,
  cl.nombre as cliente_nombre,
  a.nombre as asesor_nombre,
  ev.evidencias,
  i.tiene_evidencia_digital or ev.evidencias > 0 as tiene_evidencia_digital_total
from public.intervenciones_cauce i
join public.clientes cl on cl.cliente_id = i.cliente_id
left join public.asesores a on a.asesor_id = i.asesor_id
cross join lateral (
  select count(*)::integer as evidencias
  from public.evidence e
  where e.intervencion_id = i.intervencion_id
) ev;

-- ---------------------------------------------------------------------------
-- v_dataset_entrenamiento: informe_datos_cliente.md §4, credito_id x periodo.
--   * Inputs only use months up to t; deterioro_60d only looks at t+1 and t+2.
--   * Months are joined by date, so a missing month is a gap, not the next row.
--   * deterioro_60d is NULL while t+1 and t+2 are not both observed and nothing
--     deteriorated yet (unknown, not "healthy").
--   * split is a stable hash of cliente_id (70/20/10), so all loans of a client fall in
--     the same partition. Split by time as well when training.
--   * No codigo_cliente, nombre or other personal data.
--   * creditos columns (reprogramming, guarantee, installments paid) are the current
--     snapshot; meses_desde_apoyo ignores supports dated after t.
-- ---------------------------------------------------------------------------
create view public.v_dataset_entrenamiento
with (security_invoker = true)
as
with h as (
  select
    hp.*,
    public.periodo_a_fecha(hp.periodo) as mes,
    max(hp.dias_atraso) over w3 as dias_atraso_max_3m,
    max(hp.dias_atraso) over w6 as dias_atraso_max_6m,
    count(*) filter (where hp.pago_parcial_flag) over w3 as pagos_parciales_3m
  from public.historial_pagos_mensual hp
  window
    w3 as (partition by hp.credito_id order by public.periodo_a_fecha(hp.periodo)
           range between interval '2 months' preceding and current row),
    w6 as (partition by hp.credito_id order by public.periodo_a_fecha(hp.periodo)
           range between interval '5 months' preceding and current row)
)
select
  h.credito_id,
  cl.cliente_id,
  cl.ubigeo,
  h.periodo,
  case
    when abs(hashtext(cl.cliente_id::text)::bigint) % 10 < 7 then 'train'
    when abs(hashtext(cl.cliente_id::text)::bigint) % 10 < 9 then 'val'
    else 'test'
  end as split,
  (case
    when h1.dias_atraso > 8 or h2.dias_atraso > 8
      or (h.calificacion_sbs = 'normal' and h1.calificacion_sbs <> 'normal')
      or (h.calificacion_sbs = 'normal' and h2.calificacion_sbs <> 'normal') then 1
    when h1.credito_id is not null and h2.credito_id is not null then 0
  end)::smallint as deterioro_60d,
  cl.tipo_persona,
  cl.fuente_ingreso_persona,
  cl.sector_economico,
  cl.rubro_actividad,
  r.sensibilidad_lluvia_inund,
  r.sensibilidad_bloqueo_vias,
  cr.tipo_credito_sbs,
  cl.antiguedad_negocio_meses,
  cl.antiguedad_cliente_meses,
  h.saldo_cierre_mes::float8 as saldo_capital,
  (cr.cuota_mensual / nullif(h.excedente_neto_mensual, 0))::float8 as ratio_cuota_excedente,
  (cr.cuotas_pagadas::numeric / cr.plazo_meses)::float8 as avance_credito_pct,
  (cr.tipo_garantia_sbs <> 'sin_garantia')::integer::smallint as tiene_garantia_preferida,
  (cr.valor_garantia / nullif(h.saldo_cierre_mes, 0))::float8 as cobertura_garantia_pct,
  cr.es_reprogramado::integer::smallint as es_reprogramado,
  cr.es_refinanciado::integer::smallint as es_refinanciado,
  cr.num_reprogramaciones,
  case
    when cr.fecha_ultimo_apoyo is not null and cr.fecha_ultimo_apoyo < h.mes + interval '1 month'
    then (
      (extract(year from h.mes) - extract(year from cr.fecha_ultimo_apoyo)) * 12
      + extract(month from h.mes) - extract(month from cr.fecha_ultimo_apoyo)
    )::smallint
  end as meses_desde_apoyo,
  h.dias_atraso as dias_atraso_t,
  h.dias_atraso_max_3m,
  h.dias_atraso_max_6m,
  (h.monto_pagado_mes / nullif(h.monto_exigible_mes, 0))::float8 as ratio_pago_mes,
  h.pagos_parciales_3m::smallint as pagos_parciales_3m,
  (array_position(
    array['normal', 'cpp', 'deficiente', 'dudoso', 'perdida']::text[], h.calificacion_sbs::text
  ) - 1)::smallint as calificacion_sbs_num,
  ee.num_entidades_sf,
  ee.nuevos_creditos_3m,
  (ee.deuda_total_sf / nullif(h.saldo_cierre_mes, 0))::float8 as ratio_deuda_sf_caja,
  (ee.deuda_vencida_sf > 0)::integer::smallint as tiene_vencido_sf,
  exists (
    select 1 from public.intervenciones_cauce i
    where i.cliente_id = cl.cliente_id
      and i.fecha_alerta >= h.mes - interval '2 months'
      and i.fecha_alerta < h.mes + interval '1 month'
  )::integer::smallint as tuvo_intervencion_prev_3m,
  c.prob_emergencia_climatica::float8 as prob_emergencia_climatica,
  c.lluvia_anom_lag1_mm::float8 as lluvia_anom_lag1_mm,
  c.lluvia_3m_mm::float8 as lluvia_3m_mm,
  c.icen_lag1::float8 as icen_lag1,
  c.nino_costero::integer::smallint as nino_costero,
  d.inund_riesgo_nivel,
  d.mm_riesgo_nivel,
  d.vias_km::float8 as vias_km,
  (c.prob_emergencia_climatica * r.sensibilidad_lluvia_inund)::float8 as inter_clima_rubro_lluvia,
  d.mm_riesgo_nivel * r.sensibilidad_bloqueo_vias as inter_huaico_rubro_vias
from h
join public.creditos cr on cr.credito_id = h.credito_id
join public.clientes cl on cl.cliente_id = cr.cliente_id
join public.catalogo_rubros r on r.rubro_actividad = cl.rubro_actividad
join public.distritos d on d.ubigeo = cl.ubigeo
left join public.historial_pagos_mensual h1
  on h1.credito_id = h.credito_id
  and public.periodo_a_fecha(h1.periodo) = h.mes + interval '1 month'
left join public.historial_pagos_mensual h2
  on h2.credito_id = h.credito_id
  and public.periodo_a_fecha(h2.periodo) = h.mes + interval '2 months'
left join public.endeudamiento_externo ee
  on ee.cliente_id = cl.cliente_id and ee.periodo = h.periodo
left join public.clima_distrito_mensual c
  on c.ubigeo = cl.ubigeo and c.periodo = h.periodo;

-- ---------------------------------------------------------------------------
-- Row level security.
-- ---------------------------------------------------------------------------
do $$
declare
  t text;
begin
  -- Client, loan and operational data: only the service role (the API).
  foreach t in array array[
    'agencias', 'asesores', 'clientes', 'creditos', 'historial_pagos_mensual',
    'endeudamiento_externo', 'intervenciones_cauce', 'evaluaciones_riesgo', 'alertas',
    'auditoria'
  ]
  loop
    execute format('alter table public.%I enable row level security', t);
  end loop;
  -- Reference data: readable by any signed-in user.
  foreach t in array array[
    'distritos', 'catalogo_rubros', 'clima_distrito_mensual', 'tasas_provision_sbs'
  ]
  loop
    execute format('alter table public.%I enable row level security', t);
    execute format(
      'create policy "authenticated can read" on public.%I for select to authenticated using (true)', t);
  end loop;
end;
$$;

-- ---------------------------------------------------------------------------
-- Reference data.
-- ---------------------------------------------------------------------------
insert into public.tasas_provision_sbs (calificacion_sbs, tipo_garantia_sbs, tasa) values
  ('normal', 'sin_garantia', 0.0100),
  ('normal', 'preferida', 0.0100),
  ('normal', 'muy_rapida_realizacion', 0.0100),
  ('normal', 'autoliquidable', 0.0100),
  ('cpp', 'sin_garantia', 0.0500),
  ('cpp', 'preferida', 0.0250),
  ('cpp', 'muy_rapida_realizacion', 0.0125),
  ('cpp', 'autoliquidable', 0.0100),
  ('deficiente', 'sin_garantia', 0.2500),
  ('deficiente', 'preferida', 0.1250),
  ('deficiente', 'muy_rapida_realizacion', 0.0625),
  ('deficiente', 'autoliquidable', 0.0100),
  ('dudoso', 'sin_garantia', 0.6000),
  ('dudoso', 'preferida', 0.3000),
  ('dudoso', 'muy_rapida_realizacion', 0.1500),
  ('dudoso', 'autoliquidable', 0.0100),
  ('perdida', 'sin_garantia', 1.0000),
  ('perdida', 'preferida', 0.6000),
  ('perdida', 'muy_rapida_realizacion', 0.3000),
  ('perdida', 'autoliquidable', 0.0100);

-- Trujillo province (INEI ubigeo). Risk levels come from CENEPRED when loaded.
insert into public.distritos (ubigeo, nombre, provincia, departamento) values
  ('130101', 'Trujillo', 'Trujillo', 'La Libertad'),
  ('130102', 'El Porvenir', 'Trujillo', 'La Libertad'),
  ('130103', 'Florencia de Mora', 'Trujillo', 'La Libertad'),
  ('130104', 'Huanchaco', 'Trujillo', 'La Libertad'),
  ('130105', 'La Esperanza', 'Trujillo', 'La Libertad'),
  ('130106', 'Laredo', 'Trujillo', 'La Libertad'),
  ('130107', 'Moche', 'Trujillo', 'La Libertad'),
  ('130108', 'Poroto', 'Trujillo', 'La Libertad'),
  ('130109', 'Salaverry', 'Trujillo', 'La Libertad'),
  ('130110', 'Simbal', 'Trujillo', 'La Libertad'),
  ('130111', 'Victor Larco Herrera', 'Trujillo', 'La Libertad');

-- Starting sensitivities per activity (1 to 5). Adjust them with the business team.
insert into public.catalogo_rubros (
  rubro_actividad, sector_economico, sensibilidad_lluvia_inund, sensibilidad_bloqueo_vias,
  sensibilidad_sequia
) values
  ('bodega_abarrotes', 'comercio', 4, 4, 1),
  ('puesto_mercado', 'comercio', 5, 4, 1),
  ('farmacia', 'comercio', 2, 3, 1),
  ('venta_ambulatoria', 'comercio', 5, 3, 1),
  ('restaurante', 'servicios', 3, 5, 2),
  ('taller_mecanico', 'servicios', 3, 3, 1),
  ('servicios_personales', 'servicios', 2, 2, 1),
  ('asalariado_privado', 'servicios', 1, 2, 1),
  ('asalariado_publico', 'servicios', 1, 1, 1),
  ('transporte_carga', 'transporte', 3, 5, 1),
  ('transporte_pasajeros', 'transporte', 3, 5, 1),
  ('mototaxi', 'transporte', 4, 4, 1),
  ('panaderia', 'manufactura', 3, 4, 2),
  ('confeccion_textil', 'manufactura', 2, 3, 1),
  ('carpinteria', 'manufactura', 3, 3, 1),
  ('construccion_obras', 'construccion', 4, 4, 1),
  ('cultivo_arroz', 'agricultura', 4, 3, 5),
  ('cultivo_secano', 'agricultura', 4, 3, 5),
  ('crianza_animales', 'agricultura', 3, 3, 4),
  ('asalariado_agroindustria', 'agricultura', 2, 3, 3);
