import { z } from 'zod'
import { jsonObjectField } from '@/lib/json'
import { STEP_TYPES } from '../types'

export const addStepSchema = z.object({
  type: z.enum(STEP_TYPES),
  params: jsonObjectField(),
})
export type AddStepValues = z.infer<typeof addStepSchema>

export const pipelineMetaSchema = z.object({
  name: z.string().trim().min(1, 'Pipeline name is required'),
  dataset_id: z.string().min(1, 'Select a dataset'),
})
export type PipelineMetaValues = z.infer<typeof pipelineMetaSchema>
