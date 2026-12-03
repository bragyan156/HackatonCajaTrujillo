import { useMutation } from '@tanstack/react-query'
import { predict } from '../api/inference-api'

export function usePredict() {
  return useMutation({ mutationFn: predict })
}
