import { z } from 'zod'
import { campoJsonObjeto } from '@/features/laboratorio/json'
import { STEP_TYPES } from '../types'

export const addStepSchema = z.object({
  type: z.enum(STEP_TYPES),
  params: campoJsonObjeto(),
})
export type AddStepValues = z.infer<typeof addStepSchema>

export const pipelineMetaSchema = z.object({
  name: z.string().trim().min(1, 'El nombre del pipeline es obligatorio'),
  dataset_id: z.string().min(1, 'Selecciona un dataset'),
})
export type PipelineMetaValues = z.infer<typeof pipelineMetaSchema>
