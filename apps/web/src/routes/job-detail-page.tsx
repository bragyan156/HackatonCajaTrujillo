import { useParams } from 'react-router'
import { JobDetail } from '@/features/job/components/job-detail'
import { useJob } from '@/features/job/hooks/use-job'
import { PageHeader, QueryState } from './page-header'

export function JobDetailPage() {
  const { jobId } = useParams()
  const job = useJob(jobId)
  return (
    <>
      <PageHeader title="Job" description={jobId} />
      <QueryState isPending={job.isPending} error={job.error} />
      {job.data ? <JobDetail job={job.data} /> : null}
    </>
  )
}
