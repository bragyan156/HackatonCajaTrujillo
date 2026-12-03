export function errorMessage(error: unknown): string | undefined {
  if (!error) return undefined
  return error instanceof Error ? error.message : 'Something went wrong'
}
