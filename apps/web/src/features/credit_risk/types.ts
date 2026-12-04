import type { components } from '@repo/api-client'

type S = components['schemas']

export type ProvisionSummary = S['ForecastSummaryOut']
export type ProvisionTotals = S['WindowTotalsOut']
export type ProvisionZone = S['ZoneOut']
