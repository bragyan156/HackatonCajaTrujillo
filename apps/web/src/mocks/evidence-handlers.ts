import type { components } from '@repo/api-client'
import { http, HttpResponse } from 'msw'
import { env } from '@/lib/env'
import { IDS, mockDb } from './db'

type S = components['schemas']

const base = `${env.apiUrl}/api/v1/evidence`
const NOW = '2026-12-03T10:00:00Z'
export const MOCK_IMAGE_URL = 'http://storage.test/object/evidence.jpg'
export const MOCK_EVIDENCE_UPLOAD_URL = 'http://storage.test/evidence-upload'

const ok = <T>(data: T, status = 200) => HttpResponse.json({ data }, { status })
const fail = (status: number, code: string, message: string) =>
  HttpResponse.json({ error: { code, message } }, { status })

let counter = 500
const newId = () => `60000000-0000-4000-8000-${String(++counter).padStart(12, '0')}`

/** What the extractor "reads" from every mocked document. */
export const MOCK_EXTRACTION: S['ExtractedDataOut'] = {
  document_type: 'sales_notebook',
  document_date: '2026-01-05',
  currency: 'PEN',
  total: 150.5,
  confidence: 'medium',
  warnings: ['Una línea no se pudo leer'],
  entries: [
    {
      description: 'Venta de pan',
      amount: 120.5,
      movement: 'income',
      entry_date: '2026-01-05',
      quantity: null,
      unit_price: null,
    },
    {
      description: 'Compra de harina',
      amount: 45,
      movement: 'expense',
      entry_date: '2026-01-06',
      quantity: null,
      unit_price: null,
    },
  ],
  income_total: 120.5,
  expense_total: 45,
}

export function makeEvidence(overrides: Partial<S['EvidenceOut']> = {}): S['EvidenceOut'] {
  return {
    id: newId(),
    kind: 'photo',
    status: 'stored',
    client_code: 'C-1',
    description: null,
    content_type: 'image/jpeg',
    job_id: null,
    extraction: null,
    error: null,
    created_by: IDS.user,
    reviewed_by: null,
    confirmed_at: null,
    created_at: NOW,
    updated_at: NOW,
    ...overrides,
  }
}

function toOut(body: S['ExtractedDataIn']): S['ExtractedDataOut'] {
  const entries = body.entries.map((e) => ({
    description: e.description,
    amount: Number(e.amount),
    movement: e.movement,
    entry_date: e.entry_date ?? null,
    quantity: e.quantity == null ? null : Number(e.quantity),
    unit_price: e.unit_price == null ? null : Number(e.unit_price),
  }))
  const sum = (m: 'income' | 'expense') =>
    entries.filter((e) => e.movement === m).reduce((acc, e) => acc + e.amount, 0)
  return {
    document_type: body.document_type,
    document_date: body.document_date ?? null,
    currency: body.currency ?? 'PEN',
    total: body.total == null ? null : Number(body.total),
    confidence: body.confidence ?? 'high',
    warnings: body.warnings ?? [],
    entries,
    income_total: sum('income'),
    expense_total: sum('expense'),
  }
}

function summarize(items: S['EvidenceOut'][]): S['EvidenceSummaryOut'] {
  const confirmed = items.filter((e) => e.status === 'confirmed' && e.extraction)
  const days = new Map<string, { income: number; expense: number }>()
  const types = new Map<string, S['DocumentTypeAmountsOut']>()
  let income = 0
  let expense = 0
  for (const item of confirmed) {
    const data = item.extraction as S['ExtractedDataOut']
    const type = types.get(data.document_type) ?? {
      document_type: data.document_type,
      document_count: 0,
      income: 0,
      expense: 0,
    }
    type.document_count += 1
    for (const e of data.entries) {
      if (e.movement === 'income') income += e.amount
      else expense += e.amount
      type[e.movement] += e.amount
      const day = e.entry_date ?? data.document_date
      if (day) {
        const slot = days.get(day) ?? { income: 0, expense: 0 }
        slot[e.movement] += e.amount
        days.set(day, slot)
      }
    }
    types.set(data.document_type, type)
  }
  return {
    confirmed_documents: confirmed.length,
    pending_review: items.filter((e) => e.status === 'needs_review').length,
    photos: items.filter((e) => e.kind === 'photo').length,
    income_total: income,
    expense_total: expense,
    net: income - expense,
    currencies: [
      ...new Set(confirmed.map((e) => (e.extraction as S['ExtractedDataOut']).currency)),
    ],
    by_date: [...days.entries()].sort().map(([day, v]) => ({ day, ...v })),
    by_document_type: [...types.values()],
  }
}

const find = (id: unknown) => mockDb.evidence.find((e) => e.id === String(id))

function replace(item: S['EvidenceOut']) {
  mockDb.evidence = mockDb.evidence.map((e) => (e.id === item.id ? item : e))
  return item
}

export const evidenceHandlers = [
  http.post(`${base}/uploads`, async ({ request }) => {
    const { filename } = (await request.json()) as S['EvidenceUploadUrlIn']
    const extension = filename.split('.').pop()?.toLowerCase() ?? ''
    if (!['jpg', 'jpeg', 'png', 'webp'].includes(extension))
      return fail(
        422,
        'validation_error',
        'Only .jpg, .jpeg, .png and .webp images can be uploaded',
      )
    const uploadId = newId()
    const path = `evidence/uploads/${uploadId}.${extension}`
    return ok(
      {
        path,
        signed_url: `${MOCK_EVIDENCE_UPLOAD_URL}/${uploadId}`,
        token: 't',
      } satisfies S['UploadUrlOut'],
      201,
    )
  }),
  http.put(`${MOCK_EVIDENCE_UPLOAD_URL}/:uploadId`, () => new HttpResponse(null, { status: 200 })),
  http.post(`${base}/photos`, async ({ request }) => {
    const body = (await request.json()) as S['EvidenceCreateIn']
    const item = makeEvidence({
      client_code: body.client_code,
      description: body.description ?? null,
    })
    mockDb.evidence.unshift(item)
    return ok(item, 201)
  }),
  http.post(`${base}/documents`, async ({ request }) => {
    const body = (await request.json()) as S['EvidenceCreateIn']
    const item = makeEvidence({
      kind: 'document',
      status: 'queued',
      client_code: body.client_code,
      description: body.description ?? null,
      job_id: newId(),
    })
    mockDb.evidence.unshift(item)
    return ok(item, 202)
  }),
  http.get(`${base}/summary`, ({ request }) => {
    const client = new URL(request.url).searchParams.get('client_code')
    return ok(summarize(mockDb.evidence.filter((e) => !client || e.client_code === client)))
  }),
  http.get(base, ({ request }) => {
    const params = new URL(request.url).searchParams
    const client = params.get('client_code')
    const kind = params.get('kind')
    return ok(
      mockDb.evidence.filter(
        (e) => (!client || e.client_code === client) && (!kind || e.kind === kind),
      ),
    )
  }),
  http.get(`${base}/:evidenceId`, ({ params }) => {
    const item = find(params.evidenceId)
    if (!item) return fail(404, 'not_found', 'Evidence not found')
    // A queued document is "extracted" by the time it is polled again.
    if (item.status === 'queued') {
      replace({ ...item, status: 'extracting' })
      return ok(item)
    }
    if (item.status === 'extracting')
      return ok(replace({ ...item, status: 'needs_review', extraction: MOCK_EXTRACTION }))
    return ok(item)
  }),
  http.get(`${base}/:evidenceId/image-url`, () => ok({ url: MOCK_IMAGE_URL, expires_in: 600 })),
  http.put(`${base}/:evidenceId/extraction`, async ({ params, request }) => {
    const item = find(params.evidenceId)
    if (!item) return fail(404, 'not_found', 'Evidence not found')
    const body = (await request.json()) as S['ExtractedDataIn']
    return ok(
      replace({
        ...item,
        status: 'needs_review',
        extraction: toOut(body),
        updated_at: new Date().toISOString(),
      }),
    )
  }),
  http.post(`${base}/:evidenceId/confirm`, ({ params }) => {
    const item = find(params.evidenceId)
    if (!item) return fail(404, 'not_found', 'Evidence not found')
    if (item.status !== 'needs_review')
      return fail(409, 'invalid_evidence_transition', 'Cannot confirm')
    return ok(replace({ ...item, status: 'confirmed', confirmed_at: NOW, reviewed_by: IDS.user }))
  }),
]
