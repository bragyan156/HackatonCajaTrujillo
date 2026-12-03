import path from 'node:path'
import { fileURLToPath } from 'node:url'
import { expect, test } from '@playwright/test'

const csvPath = path.join(
  path.dirname(fileURLToPath(import.meta.url)),
  '..',
  'fixtures',
  'customers.csv',
)
const email = process.env.E2E_USER_EMAIL ?? 'analyst@example.com'
const password = process.env.E2E_USER_PASSWORD ?? ''

// Requires the full stack: supabase start, api, worker, redis and the web dev server.
test('login -> upload CSV -> clean -> train -> predict', async ({ page }) => {
  test.skip(!password, 'E2E_USER_PASSWORD is not set')
  const datasetName = `e2e-${Date.now()}`

  // login
  await page.goto('/login')
  await page.getByLabel('Email').fill(email)
  await page.getByLabel('Password').fill(password)
  await page.getByRole('button', { name: 'Sign in' }).click()
  await expect(page.getByRole('heading', { name: 'Datasets' })).toBeVisible()

  // create dataset + upload CSV
  await page.getByLabel('Name').fill(datasetName)
  await page.getByRole('button', { name: 'Create dataset' }).click()
  await page.getByRole('link', { name: datasetName }).click()
  await page.getByLabel('CSV file').setInputFiles(csvPath)
  await page.getByRole('button', { name: 'Upload CSV' }).click()
  await expect(page.getByRole('table', { name: 'Versions' }).getByText('v1')).toBeVisible()

  // clean: build a pipeline and run it
  await page.goto('/cleaning')
  await page.getByLabel('Step type').selectOption('dedupe')
  await page.getByRole('button', { name: 'Add step' }).click()
  await page.getByLabel('Pipeline name').fill('dedupe-only')
  await page.getByLabel('Dataset', { exact: true }).first().selectOption({ label: datasetName })
  await page.getByRole('button', { name: 'Save pipeline' }).click()
  await page
    .getByLabel('Pipeline', { exact: true })
    .selectOption({ label: 'dedupe-only (1 steps)' })
  await page.locator('#clean-dataset').selectOption({ label: datasetName })
  await page.locator('#clean-version').selectOption({ label: 'v1' })
  await page.getByRole('button', { name: 'Run pipeline' }).click()
  await page.getByRole('link', { name: /Follow job/ }).click()
  await expect(page.getByText('succeeded')).toBeVisible({ timeout: 60_000 })

  // train
  await page.goto('/training')
  await page.locator('#train-dataset').selectOption({ label: datasetName })
  await page.locator('#train-version').selectOption({ index: 1 })
  await page.getByLabel('Target column').fill('churned')
  await page.getByLabel('Algorithm').selectOption('random_forest')
  await page.getByRole('button', { name: 'Start training' }).click()
  await page.getByRole('link', { name: /Follow job/ }).click()
  await expect(page.getByText('succeeded')).toBeVisible({ timeout: 90_000 })

  // predict
  await page.goto('/inference')
  await page.getByLabel('Model').selectOption({ index: 1 })
  await page
    .getByLabel('Rows (JSON array)')
    .fill('[{"age": 30, "income": 40000, "segment": "basic"}]')
  await page.getByRole('button', { name: 'Predict' }).click()
  await expect(page.getByTestId('predictions')).toBeVisible()
})
