import { z } from 'zod'

export const startExtractionSchema = z.object({
  source_id: z.string().min(1, 'Selecciona una fuente'),
  dataset_id: z.string().min(1, 'Selecciona un dataset'),
})

export type StartExtractionValues = z.infer<typeof startExtractionSchema>
