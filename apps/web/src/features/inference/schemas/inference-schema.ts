import { z } from 'zod'
import { tryParseJson } from '@/lib/json'

export const predictSchema = z.object({
  model_id: z.string().min(1, 'Selecciona un modelo'),
  rows: z.string().refine((text) => {
    const parsed = tryParseJson(text)
    return (
      Array.isArray(parsed) &&
      parsed.length > 0 &&
      parsed.every((r) => typeof r === 'object' && r !== null)
    )
  }, 'Ingresa un arreglo JSON de filas (objetos)'),
})
export type PredictValues = z.infer<typeof predictSchema>
