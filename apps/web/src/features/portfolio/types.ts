import type { components } from '@repo/api-client'

type S = components['schemas']

export type Workspace = S['WorkspaceOut']
export type PortfolioClient = S['PortfolioClientOut']
export type TrendPoint = S['TrendPointOut']
export type PortfolioMonitor = S['MonitorOut']
export type AgencyOutlook = S['AgencyOutlookOut']

export interface PortfolioData {
  workspace: Workspace
  clients: PortfolioClient[]
  trend: TrendPoint[]
  monitor: PortfolioMonitor
}
