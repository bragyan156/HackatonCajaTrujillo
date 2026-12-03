import { z } from 'zod'

export const createDatasetSchema = z.object({
  name: z.string().trim().min(1, 'El nombre es obligatorio').max(120, 'El nombre es demasiado largo'),
  description: z.string().trim().max(500, 'La descripción es demasiado larga').optional(),
})

export type CreateDatasetValues = z.infer<typeof createDatasetSchema>
