import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { createSource, listSources } from '../api/source-api'

export const sourceKeys = {
  all: ['sources'] as const,
  list: () => [...sourceKeys.all, 'list'] as const,
}

export function useSources() {
  return useQuery({ queryKey: sourceKeys.list(), queryFn: listSources })
}

export function useCreateSource() {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: createSource,
    onSuccess: () => queryClient.invalidateQueries({ queryKey: sourceKeys.all }),
  })
}
