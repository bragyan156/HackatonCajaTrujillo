import type { components } from '@repo/api-client'

type S = components['schemas']
export type CleaningPipeline = S['CleaningPipelineOut']
export type CleaningPipelineCreate = S['PipelineCreateIn']
export type CleaningStep = S['CleaningStepDto']
export type CleaningStepType = CleaningStep['type']
export type CleaningRunCreate = S['CleaningRunStartIn']
export const STEP_TYPES: readonly CleaningStepType[] = [
  'dedupe',
  'null_strategy',
  'cast',
  'outlier',
  'normalize',
]
