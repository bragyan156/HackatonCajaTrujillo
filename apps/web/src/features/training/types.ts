import type { components } from '@repo/api-client'

export type TrainingJob = components['schemas']['TrainingJobOut']
export type TrainingJobCreate = components['schemas']['TrainingJobCreate']
export type Algorithm = TrainingJobCreate['algorithm']
export const ALGORITHMS: readonly Algorithm[] = [
  'random_forest',
  'logistic_regression',
  'linear_regression',
]
