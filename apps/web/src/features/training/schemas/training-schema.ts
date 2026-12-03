import { z } from 'zod'
import { jsonObjectField } from '@/lib/json'
import { ALGORITHMS } from '../types'

export const startTrainingSchema = z.object({
  target_column: z.string().trim().min(1, 'Target column is required'),
  algorithm: z.enum(ALGORITHMS),
  hyperparameters: jsonObjectField(),
})
export type StartTrainingValues = z.infer<typeof startTrainingSchema>
