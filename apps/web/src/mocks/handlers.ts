import type { components } from '@repo/api-client'
import { http, HttpResponse } from 'msw'
import { env } from '@/lib/env'
import { IDS, makeVersion, mockDb } from './db'
import { evidenceHandlers } from './evidence-handlers'
import { riskHandlers } from './risk-handlers'

type S = components['schemas']

const base = `${env.apiUrl}/api/v1`
const NOW = '2026-12-03T10:00:00Z'
export const MOCK_UPLOAD_URL = 'http://storage.test/upload'

const ok = <T>(data: T, status = 200) => HttpResponse.json({ data }, { status })
const fail = (status: number, code: string, message: string) =>
  HttpResponse.json({ error: { code, message } }, { status })

let counter = 100
const newId = () => `90000000-0000-4000-8000-${String(++counter).padStart(12, '0')}`

export function enqueueJob(
  type: S['JobOut']['type'],
  payload: Record<string, unknown>,
): S['JobOut'] {
  const job: S['JobOut'] = {
    id: newId(),
    type,
    status: 'queued',
    progress: 0,
    logs: [],
    error: null,
    payload,
    result: null,
    created_by: IDS.user,
    created_at: NOW,
    updated_at: NOW,
  }
  mockDb.jobs.set(job.id, job)
  return job
}

/** queued on the 1st poll, running on the 2nd, succeeded from the 3rd on. */
function advanceJob(job: S['JobOut']): S['JobOut'] {
  const polls = (mockDb.jobPolls.get(job.id) ?? 0) + 1
  mockDb.jobPolls.set(job.id, polls)
  const status: S['JobOut']['status'] =
    polls <= 1 ? 'queued' : polls === 2 ? 'running' : 'succeeded'
  const updated = {
    ...job,
    status,
    progress: status === 'succeeded' ? 100 : status === 'running' ? 50 : 0,
  }
  mockDb.jobs.set(job.id, updated)
  return updated
}

export const handlers = [
  http.get(`${env.apiUrl}/health`, () => ok({ status: 'ok' })),
  http.get(`${base}/me`, () =>
    ok({ id: IDS.user, email: 'analyst@example.com', role: 'analyst' } satisfies S['MeOut']),
  ),

  http.get(`${base}/datasets`, () => ok(mockDb.datasets)),
  http.post(`${base}/datasets`, async ({ request }) => {
    const body = (await request.json()) as S['DatasetCreateIn']
    if (mockDb.datasets.some((d) => d.name === body.name)) {
      return fail(409, 'conflict', `Dataset ${body.name} already exists`)
    }
    const dataset: S['DatasetOut'] = {
      id: newId(),
      name: body.name,
      description: body.description ?? null,
      created_by: IDS.user,
      latest_version: null,
      created_at: NOW,
      updated_at: NOW,
    }
    mockDb.datasets.push(dataset)
    return ok(dataset, 201)
  }),
  http.get(`${base}/datasets/:datasetId/versions/diff`, ({ request }) => {
    const url = new URL(request.url)
    const diff: S['VersionDiffOut'] = {
      from_version_id: url.searchParams.get('from_version_id') ?? '',
      to_version_id: url.searchParams.get('to_version_id') ?? '',
      added_columns: [{ name: 'income', dtype: 'Float64', nullable: true }],
      removed_columns: [],
      changed_columns: [{ name: 'age', from_dtype: 'Int64', to_dtype: 'Float64' }],
      row_count_delta: 2,
    }
    return ok(diff)
  }),
  http.get(`${base}/datasets/:datasetId/versions/:versionId/preview`, () =>
    ok({
      columns: ['age', 'name'],
      rows: [
        { age: 31, name: 'Ana' },
        { age: 42, name: 'Luis' },
      ],
    } satisfies S['VersionPreviewOut']),
  ),
  http.get(`${base}/datasets/:datasetId/versions`, ({ params }) =>
    ok(
      mockDb.versions
        .filter((v) => v.dataset_id === params.datasetId)
        .sort((a, b) => b.version - a.version),
    ),
  ),
  http.post(`${base}/datasets/:datasetId/versions`, async ({ params, request }) => {
    const body = (await request.json()) as S['VersionCreateIn']
    const datasetId = String(params.datasetId)
    const dataset = mockDb.datasets.find((d) => d.id === datasetId)
    if (!dataset) return fail(404, 'not_found', 'Dataset not found')
    const next = mockDb.versions.filter((v) => v.dataset_id === datasetId).length + 1
    const version = makeVersion(datasetId, next + 10, {
      version: next,
      storage_path: body.storage_path,
      stage: 'raw',
    })
    mockDb.versions.push(version)
    dataset.latest_version = next
    return ok(version, 201)
  }),
  http.post(`${base}/datasets/:datasetId/uploads`, async ({ params, request }) => {
    const body = (await request.json()) as S['UploadUrlIn']
    if (!body.filename.endsWith('.csv'))
      return fail(422, 'validation_error', 'Only .csv files are accepted')
    const uploadId = newId()
    return ok(
      {
        path: `raw/${String(params.datasetId)}/uploads/${uploadId}.csv`,
        signed_url: `${MOCK_UPLOAD_URL}/${uploadId}`,
        token: 'upload-token',
      } satisfies S['UploadUrlOut'],
      201,
    )
  }),
  http.put(`${MOCK_UPLOAD_URL}/:uploadId`, () => new HttpResponse(null, { status: 200 })),
  http.get(`${base}/datasets/:datasetId`, ({ params }) => {
    const dataset = mockDb.datasets.find((d) => d.id === params.datasetId)
    if (!dataset) return fail(404, 'not_found', 'Dataset not found')
    const versions = mockDb.versions
      .filter((v) => v.dataset_id === dataset.id)
      .sort((a, b) => b.version - a.version)
    return ok({ ...dataset, versions } satisfies S['DatasetDetailOut'])
  }),

  http.get(`${base}/jobs`, ({ request }) => {
    const url = new URL(request.url)
    const type = url.searchParams.get('type')
    const status = url.searchParams.get('status')
    return ok(
      [...mockDb.jobs.values()].filter(
        (j) => (!type || j.type === type) && (!status || j.status === status),
      ),
    )
  }),
  http.get(`${base}/jobs/:jobId`, ({ params }) => {
    const job = mockDb.jobs.get(String(params.jobId))
    if (!job) return fail(404, 'not_found', 'Job not found')
    return ok(advanceJob(job))
  }),

  http.get(`${base}/sources`, () => ok(mockDb.sources)),
  http.post(`${base}/sources`, async ({ request }) => {
    const body = (await request.json()) as S['SourceCreateIn']
    const source: S['SourceOut'] = {
      id: newId(),
      name: body.name,
      type: body.type,
      config: body.config ?? {},
      has_credentials: Boolean(body.credentials),
      created_at: NOW,
      updated_at: NOW,
    }
    mockDb.sources.push(source)
    return ok(source, 201)
  }),

  http.get(`${base}/extractions`, () => ok(mockDb.extractions)),
  http.post(`${base}/extractions`, async ({ request }) => {
    const body = (await request.json()) as S['ExtractionStartIn']
    const job = enqueueJob('extraction', body)
    return ok({ job_id: job.id } satisfies S['JobAcceptedOut'], 202)
  }),

  http.get(`${base}/cleaning/pipelines`, () => ok(mockDb.pipelines)),
  http.post(`${base}/cleaning/pipelines`, async ({ request }) => {
    const body = (await request.json()) as S['PipelineCreateIn']
    const pipeline: S['CleaningPipelineOut'] = {
      id: newId(),
      ...body,
      created_by: null,
      created_at: NOW,
      updated_at: NOW,
    }
    mockDb.pipelines.push(pipeline)
    return ok(pipeline, 201)
  }),
  http.post(`${base}/cleaning/runs`, async ({ request }) => {
    const job = enqueueJob('cleaning', (await request.json()) as Record<string, unknown>)
    return ok({ job_id: job.id } satisfies S['JobAcceptedOut'], 202)
  }),

  http.get(`${base}/training/jobs`, () => ok(mockDb.trainingJobs)),
  http.post(`${base}/training/jobs`, async ({ request }) => {
    const job = enqueueJob('training', (await request.json()) as Record<string, unknown>)
    return ok({ job_id: job.id } satisfies S['JobAcceptedOut'], 202)
  }),

  http.get(`${base}/models`, () => ok(mockDb.models)),
  http.post(`${base}/models/:modelId/versions/:version/:action`, ({ params }) => {
    const model = mockDb.models.find((m) => m.id === params.modelId)
    const version = model?.versions.find((v) => v.version === Number(params.version))
    if (!version) return fail(404, 'not_found', 'Model version not found')
    version.stage = params.action === 'promote' ? 'production' : 'archived'
    return ok(version)
  }),

  http.post(`${base}/inference/predict`, async ({ request }) => {
    const body = (await request.json()) as S['PredictIn']
    return ok({ predictions: body.rows.map(() => 1), model_version: 1 } satisfies S['PredictOut'])
  }),
  http.post(`${base}/inference/batch`, async ({ request }) => {
    const job = enqueueJob('batch_inference', (await request.json()) as Record<string, unknown>)
    return ok({ job_id: job.id } satisfies S['JobAcceptedOut'], 202)
  }),
  ...evidenceHandlers,
  ...riskHandlers,
]
