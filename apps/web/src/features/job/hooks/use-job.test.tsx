import { renderHook, waitFor } from '@testing-library/react'
import { http, HttpResponse } from 'msw'
import { env } from '@/lib/env'
import { enqueueJob } from '@/mocks/handlers'
import { server } from '@/mocks/server'
import { queryWrapper } from '@/test/render'
import { useJob } from './use-job'

describe('useJob', () => {
  it('polls until the job reaches a terminal status, then stops', async () => {
    const job = enqueueJob('training', {})
    let requests = 0
    server.events.on('request:start', ({ request }) => {
      if (request.url.endsWith(`/jobs/${job.id}`)) requests += 1
    })
    const { result } = renderHook(() => useJob(job.id, { intervalMs: 20 }), {
      wrapper: queryWrapper(),
    })

    await waitFor(() => expect(result.current.data?.status).toBe('succeeded'), { timeout: 3000 })
    const settled = requests
    expect(settled).toBe(3)
    await new Promise((resolve) => setTimeout(resolve, 150))
    expect(requests).toBe(settled)
  })

  it('stops polling when the job fails', async () => {
    let requests = 0
    server.use(
      http.get(`${env.apiUrl}/api/v1/jobs/:jobId`, ({ params }) => {
        requests += 1
        return HttpResponse.json({
          data: {
            id: params.jobId,
            type: 'cleaning',
            status: 'failed',
            progress: 10,
            logs: [],
            error: 'boom',
            payload: {},
            result: null,
            created_by: null,
            created_at: '2026-12-03T10:00:00Z',
            updated_at: '2026-12-03T10:00:00Z',
          },
        })
      }),
    )
    const { result } = renderHook(
      () => useJob('90000000-0000-4000-8000-000000000999', { intervalMs: 20 }),
      {
        wrapper: queryWrapper(),
      },
    )
    await waitFor(() => expect(result.current.data?.status).toBe('failed'))
    await new Promise((resolve) => setTimeout(resolve, 120))
    expect(requests).toBe(1)
  })
})
