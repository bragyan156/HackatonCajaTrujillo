import type { components } from '@repo/api-client'
import { http, HttpResponse } from 'msw'
import { env } from '@/lib/env'
import { creditRiskHandlers } from './credit-risk-handlers'
import { IDS } from './db'
import { evidenceHandlers } from './evidence-handlers'
import { portfolioHandlers } from './portfolio-handlers'
import { riskHandlers } from './risk-handlers'

type S = components['schemas']

const ok = <T>(data: T, status = 200) => HttpResponse.json({ data }, { status })

export const handlers = [
  http.get(`${env.apiUrl}/health`, () => ok({ status: 'ok' })),
  http.get(`${env.apiUrl}/api/v1/me`, () =>
    ok({ id: IDS.user, email: 'analyst@example.com', role: 'analyst' } satisfies S['MeOut']),
  ),
  ...evidenceHandlers,
  ...riskHandlers,
  ...creditRiskHandlers,
  ...portfolioHandlers,
]
