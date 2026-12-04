import type { components } from '@repo/api-client'
import { http, HttpResponse } from 'msw'
import { env } from '@/lib/env'
import { AGENCIAS } from '@/lib/mock/zona'

type S = components['schemas']

const base = `${env.apiUrl}/api/v1/portfolio`
const noData = () =>
  HttpResponse.json({ error: { code: 'portfolio_not_found', message: 'No portfolio in tests' } }, { status: 404 })

/** Probabilities by sample agency: Virú, Chepén, Trujillo, Chiclayo, La Esperanza -> average 0.526. */
const PROBS: Record<string, number> = { 'AG-004': 0.73, 'AG-007': 0.64, 'AG-001': 0.41, 'AG-012': 0.55, 'AG-003': 0.3 }

export function makePortfolioMonitor(meses = 3): S['MonitorOut'] {
  return {
    meses,
    data_until: '2025-12',
    periodo_desde: '2026-01',
    periodo_hasta: `2026-${String(meses).padStart(2, '0')}`,
    agencies: AGENCIAS.map((a) => ({
      agencia_id: a.agenciaId,
      nombre: a.nombre,
      ubigeo: a.ubigeo,
      latitud: -8,
      longitud: -79,
      prob_max: PROBS[a.agenciaId] ?? 0.2,
      mes_pico: '2026-02',
      estado: (PROBS[a.agenciaId] ?? 0) >= 0.5 ? 'critico' : 'medio',
      distrito_pico: a.nombre,
      clientes: 100,
      clientes_expuestos: 20,
      saldo_expuesto: 150_000,
      confianza: 'media',
      serie: Array.from({ length: meses }, (_, i) => ({ periodo: `2026-0${i + 1}`, probabilidad: PROBS[a.agenciaId] ?? 0.2 })),
    })),
    alerts: [],
  }
}

/** Workspace data 404s so the session keeps the sample portfolio in `lib/mock`. */
export const portfolioHandlers = [
  http.get(`${base}/workspace`, noData),
  http.get(`${base}/clients`, noData),
  http.get(`${base}/trend`, noData),
  http.get(`${base}/monitor`, ({ request }) =>
    HttpResponse.json({ data: makePortfolioMonitor(Number(new URL(request.url).searchParams.get('meses') ?? 3)) }),
  ),
]
