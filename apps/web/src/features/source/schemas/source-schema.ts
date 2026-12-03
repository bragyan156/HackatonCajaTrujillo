import { z } from 'zod'
import { campoJsonObjeto } from '@/features/laboratorio/json'
import { SOURCE_TYPES } from '../types'

export const createSourceSchema = z.object({
  name: z.string().trim().min(1, 'El nombre es obligatorio'),
  type: z.enum(SOURCE_TYPES),
  config: campoJsonObjeto(),
  credentials: campoJsonObjeto(true),
})

export type CreateSourceValues = z.infer<typeof createSourceSchema>
