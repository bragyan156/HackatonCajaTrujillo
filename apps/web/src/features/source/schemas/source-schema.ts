import { z } from 'zod'
import { jsonObjectField } from '@/lib/json'
import { SOURCE_TYPES } from '../types'

export const createSourceSchema = z.object({
  name: z.string().trim().min(1, 'Name is required'),
  type: z.enum(SOURCE_TYPES),
  config: jsonObjectField(),
  credentials: jsonObjectField(true),
})

export type CreateSourceValues = z.infer<typeof createSourceSchema>
