import type { components } from '@repo/api-client'

type S = components['schemas']
export type CleaningPipeline = S['CleaningPipelineOut']
export type CleaningPipelineCreate = S['CleaningPipelineCreate']
export type CleaningStep = S['CleaningStep']
export type CleaningStepType = CleaningStep['type']
export type CleaningRunCreate = S['CleaningRunCreate']
export const STEP_TYPES: readonly CleaningStepType[] = [
  'dedupe',
  'null_strategy',
  'cast',
  'outlier',
  'normalize',
]
