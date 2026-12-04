import { createBrowserRouter, Navigate, type RouteObject } from 'react-router'
import { CleaningPage } from '@/routes/cleaning-page'
import { DatasetDetailPage } from '@/routes/dataset-detail-page'
import { DatasetsPage } from '@/routes/datasets-page'
import { EvidenceDetailPage } from '@/routes/evidence-detail-page'
import { EvidencePage } from '@/routes/evidence-page'
import { EvidenceSummaryPage } from '@/routes/evidence-summary-page'
import { ExtractionsPage } from '@/routes/extractions-page'
import { InferencePage } from '@/routes/inference-page'
import { JobDetailPage } from '@/routes/job-detail-page'
import { JobsPage } from '@/routes/jobs-page'
import { LoginPage } from '@/routes/login-page'
import { ModelsPage } from '@/routes/models-page'
import { NotFoundPage } from '@/routes/not-found-page'
import { ProtectedLayout } from '@/routes/protected-layout'
import { SourcesPage } from '@/routes/sources-page'
import { TrainingPage } from '@/routes/training-page'

export const routes: RouteObject[] = [
  { path: '/login', element: <LoginPage /> },
  {
    element: <ProtectedLayout />,
    children: [
      { path: '/', element: <Navigate to="/datasets" replace /> },
      { path: '/datasets', element: <DatasetsPage /> },
      { path: '/datasets/:datasetId', element: <DatasetDetailPage /> },
      { path: '/sources', element: <SourcesPage /> },
      { path: '/extractions', element: <ExtractionsPage /> },
      { path: '/cleaning', element: <CleaningPage /> },
      { path: '/training', element: <TrainingPage /> },
      { path: '/models', element: <ModelsPage /> },
      { path: '/inference', element: <InferencePage /> },
      { path: '/evidence', element: <EvidencePage /> },
      { path: '/evidence/summary', element: <EvidenceSummaryPage /> },
      { path: '/evidence/:evidenceId', element: <EvidenceDetailPage /> },
      { path: '/jobs', element: <JobsPage /> },
      { path: '/jobs/:jobId', element: <JobDetailPage /> },
      { path: '*', element: <NotFoundPage /> },
    ],
  },
]

export const createAppRouter = () => createBrowserRouter(routes)
