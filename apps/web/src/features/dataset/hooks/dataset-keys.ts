export const datasetKeys = {
  all: ['datasets'] as const,
  list: () => [...datasetKeys.all, 'list'] as const,
  detail: (id: string) => [...datasetKeys.all, 'detail', id] as const,
  versions: (id: string) => [...datasetKeys.all, 'versions', id] as const,
  preview: (id: string, versionId: string, limit: number) =>
    [...datasetKeys.all, 'preview', id, versionId, limit] as const,
  diff: (id: string, fromId: string, toId: string) =>
    [...datasetKeys.all, 'diff', id, fromId, toId] as const,
}
