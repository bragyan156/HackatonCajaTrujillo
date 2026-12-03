import type { components } from '@repo/api-client'

type S = components['schemas']

export type Dataset = S['DatasetOut']
export type DatasetDetail = S['DatasetDetailOut']
export type DatasetVersion = S['DatasetVersionOut']
export type VersionDiff = S['VersionDiffOut']
export type VersionPreview = S['VersionPreviewOut']
export type UploadUrl = S['UploadUrlOut']
export type DatasetCreate = S['DatasetCreateIn']
