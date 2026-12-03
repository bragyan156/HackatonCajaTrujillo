import { z } from 'zod'

export function tryParseJson(text: string): unknown {
  try {
    return JSON.parse(text)
  } catch {
    return undefined
  }
}

/** Zod string field that must contain a JSON object (empty allowed when `optional`). */
export function jsonObjectField(optional = false) {
  return z.string().refine(
    (text) => {
      if (optional && text.trim() === '') return true
      const parsed = tryParseJson(text)
      return typeof parsed === 'object' && parsed !== null && !Array.isArray(parsed)
    },
    { message: 'Enter a valid JSON object' },
  )
}

export function parseJsonObject(text: string): Record<string, unknown> {
  return (tryParseJson(text) ?? {}) as Record<string, unknown>
}
