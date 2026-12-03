import { z } from 'zod'

export const createDatasetSchema = z.object({
  name: z.string().trim().min(1, 'Name is required').max(120, 'Name is too long'),
  description: z.string().trim().max(500, 'Description is too long').optional(),
})

export type CreateDatasetValues = z.infer<typeof createDatasetSchema>
