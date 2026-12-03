import { z } from 'zod'

export const startExtractionSchema = z.object({
  source_id: z.string().min(1, 'Select a source'),
  dataset_id: z.string().min(1, 'Select a dataset'),
})

export type StartExtractionValues = z.infer<typeof startExtractionSchema>
