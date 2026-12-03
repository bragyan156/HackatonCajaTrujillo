import type { components } from '@repo/api-client'

type S = components['schemas']

export interface MockDb {
  datasets: S['DatasetOut'][]
  versions: S['DatasetVersionOut'][]
  jobs: Map<string, S['JobOut']>
  sources: S['SourceOut'][]
  extractions: S['ExtractionRunOut'][]
  pipelines: S['CleaningPipelineOut'][]
  trainingJobs: S['TrainingJobOut'][]
  models: S['ModelOut'][]
  evidence: S['EvidenceOut'][]
  /** Number of GET /jobs/{id} calls per job, used to simulate progress. */
  jobPolls: Map<string, number>
}

export const IDS = {
  user: '00000000-0000-4000-8000-000000000001',
  dataset: '10000000-0000-4000-8000-000000000001',
  dataset2: '10000000-0000-4000-8000-000000000002',
  version: '20000000-0000-4000-8000-000000000001',
  model: '30000000-0000-4000-8000-000000000001',
  source: '40000000-0000-4000-8000-000000000001',
}

const NOW = '2026-12-03T10:00:00Z'

export function makeVersion(
  datasetId: string,
  version: number,
  overrides: Partial<S['DatasetVersionOut']> = {},
): S['DatasetVersionOut'] {
  return {
    id: `20000000-0000-4000-8000-0000000000${String(version).padStart(2, '0')}`,
    dataset_id: datasetId,
    version,
    stage: 'raw',
    parent_version_id: null,
    schema_snapshot: { columns: [{ name: 'age', dtype: 'Int64', nullable: false }] },
    row_count: 3,
    checksum: 'a'.repeat(64),
    storage_path: `raw/${datasetId}/v${version}.parquet`,
    quality_report: null,
    created_at: NOW,
    ...overrides,
  }
}

function seed(): MockDb {
  const datasets: S['DatasetOut'][] = [
    {
      id: IDS.dataset,
      name: 'Customers',
      description: 'Customer records',
      created_by: IDS.user,
      latest_version: 1,
      created_at: NOW,
      updated_at: NOW,
    },
    {
      id: IDS.dataset2,
      name: 'Loans',
      description: null,
      created_by: IDS.user,
      latest_version: null,
      created_at: NOW,
      updated_at: NOW,
    },
  ]
  return {
    datasets,
    versions: [makeVersion(IDS.dataset, 1)],
    jobs: new Map(),
    sources: [
      {
        id: IDS.source,
        name: 'Public CSV',
        type: 'file',
        config: {},
        has_credentials: false,
        created_at: NOW,
        updated_at: NOW,
      },
    ],
    extractions: [],
    pipelines: [],
    trainingJobs: [],
    models: [
      {
        id: IDS.model,
        name: 'churn',
        description: null,
        created_at: NOW,
        updated_at: NOW,
        versions: [
          {
            id: '50000000-0000-4000-8000-000000000001',
            model_id: IDS.model,
            version: 1,
            stage: 'staging',
            algorithm: 'random_forest',
            metrics: { accuracy: 0.9 },
            artifact_path: `models/${IDS.model}/1/model.joblib`,
            training_job_id: null,
            dataset_version_id: null,
            created_at: NOW,
            updated_at: NOW,
          },
        ],
      },
    ],
    evidence: [],
    jobPolls: new Map(),
  }
}

export let mockDb: MockDb = seed()

export function resetMockDb(): void {
  mockDb = seed()
}
