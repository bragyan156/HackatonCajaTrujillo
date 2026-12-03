import { z } from 'zod'
import { tryParseJson } from '@/lib/json'

/** Zod string field that must hold a JSON object (empty allowed when `opcional`), with Spanish copy. */
export function campoJsonObjeto(opcional = false) {
  return z.string().refine(
    (texto) => {
      if (opcional && texto.trim() === '') return true
      const valor = tryParseJson(texto)
      return typeof valor === 'object' && valor !== null && !Array.isArray(valor)
    },
    { message: 'Ingresa un objeto JSON válido' },
  )
}
