import { z } from 'zod'
import { campoJsonObjeto } from '@/features/laboratorio/json'
import { ALGORITHMS } from '../types'

export const startTrainingSchema = z.object({
  target_column: z.string().trim().min(1, 'La columna objetivo es obligatoria'),
  algorithm: z.enum(ALGORITHMS),
  hyperparameters: campoJsonObjeto(),
})
export type StartTrainingValues = z.infer<typeof startTrainingSchema>
