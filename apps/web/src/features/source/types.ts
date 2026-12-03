import type { components } from '@repo/api-client'

export type Source = components['schemas']['SourceOut']
export type SourceCreate = components['schemas']['SourceCreateIn']
export type SourceType = Source['type']
export const SOURCE_TYPES: readonly SourceType[] = ['api', 'file', 'database', 'scraping']
