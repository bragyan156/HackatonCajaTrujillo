import type { components } from '@repo/api-client'
import { http, HttpResponse } from 'msw'
import { env } from '@/lib/env'

type S = components['schemas']

const base = `${env.apiUrl}/api/v1/credit-risk`

function periodo(meses: number) {
  return { periodo_desde: '2026-01', periodo_hasta: `2026-${String(meses).padStart(2, '0')}` }
}

/** Expected provision expense grows with the window so tests can tell windows apart. */
export function makeProvisionSummary(meses = 3): S['ForecastSummaryOut'] {
  return {
    data_until: '2025-12',
    generated_at: '2026-12-04T12:06:20+00:00',
    max_months: 6,
    totals: {
      meses,
      ...periodo(meses),
      zonas_por_estado: { critico: 2, alto: 5, medio: 9, bajo: 40, sin_dato: 1 },
      clientes: 1200,
      clientes_afectados: 85 * meses,
      creditos: 1500,
      saldo_capital: 12_500_000,
      provision_constituida: 410_000,
      provision_requerida_esperada: 410_000 + 25_000 * meses,
      gasto_provisiones_esperado: 25_000 * meses,
      gasto_por_estado: { critico: 15_000 * meses, alto: 10_000 * meses },
    },
  }
}

export function makeProvisionZone(overrides: Partial<S['ZoneOut']> = {}): S['ZoneOut'] {
  return {
    meses: 3,
    data_until: '2025-12',
    ...periodo(overrides.meses ?? 3),
    ubigeo: '130101',
    departamento: 'LA LIBERTAD',
    provincia: 'TRUJILLO',
    distrito: 'TRUJILLO',
    latitud: -8.1175,
    longitud: -79.0252,
    prob_max: 0.46,
    prob_alguna: 0.69,
    mes_pico: '2026-03',
    estado: 'alto',
    meses_alerta: 1,
    clientes: 151,
    creditos: 173,
    clientes_afectados: 3,
    saldo_capital: 1_800_000,
    provision_constituida: 60_000,
    provision_requerida_esperada: 64_000,
    gasto_provisiones_esperado: 4_000,
    ...overrides,
  }
}

export function makeProvisionZones(meses = 3): S['ZoneOut'][] {
  return [
    makeProvisionZone({ meses }),
    makeProvisionZone({
      meses,
      ubigeo: '131201',
      provincia: 'VIRU',
      distrito: 'VIRU',
      estado: 'critico',
      prob_max: 0.81,
      mes_pico: '2026-02',
      clientes_afectados: 40,
      gasto_provisiones_esperado: 18_000,
    }),
    makeProvisionZone({
      meses,
      ubigeo: '130105',
      distrito: 'LA ESPERANZA',
      estado: 'bajo',
      prob_max: 0.12,
      clientes_afectados: 0,
      gasto_provisiones_esperado: 0,
    }),
  ]
}

function meses(request: Request) {
  return Number(new URL(request.url).searchParams.get('meses') ?? 3)
}

export const creditRiskHandlers = [
  http.get(`${base}/forecast/summary`, ({ request }) =>
    HttpResponse.json({ data: makeProvisionSummary(meses(request)) }),
  ),
  http.get(`${base}/forecast/zones`, ({ request }) =>
    HttpResponse.json({ data: makeProvisionZones(meses(request)) }),
  ),
]
