import path from 'node:path'
import { fileURLToPath } from 'node:url'
import { expect, test } from '@playwright/test'

const csvPath = path.join(
  path.dirname(fileURLToPath(import.meta.url)),
  '..',
  'fixtures',
  'customers.csv',
)
const email = process.env.E2E_EMAIL ?? 'analyst@example.com'
const password = process.env.E2E_PASSWORD ?? ''

// Creates datasets and jobs: run it only against the LOCAL stack (supabase start, api, worker, redis, web dev server
// pointing at local Supabase), never against a shared remote database. Needs a user that can write (admin or analyst).
test('login -> upload CSV -> clean -> train -> predict', async ({ page }) => {
  test.skip(!password, 'E2E_PASSWORD is not set')
  const datasetName = `e2e-${Date.now()}`

  // login
  await page.goto('/login')
  await page.getByLabel('Correo').fill(email)
  await page.getByLabel('Contraseña').fill(password)
  await page.getByRole('button', { name: 'Iniciar sesión' }).click()
  await expect(page.getByRole('heading', { name: 'Datasets' })).toBeVisible()

  // create dataset + upload CSV
  await page.getByLabel('Nombre', { exact: true }).fill(datasetName)
  await page.getByRole('button', { name: 'Crear dataset' }).click()
  await page.getByRole('link', { name: datasetName }).click()
  await page.getByLabel('Archivo CSV').setInputFiles(csvPath)
  await page.getByRole('button', { name: 'Subir CSV' }).click()
  await expect(page.getByRole('table', { name: 'Versiones' }).getByText('v1')).toBeVisible()

  // clean: build a pipeline and run it
  await page.goto('/cleaning')
  await page.getByLabel('Tipo de paso').selectOption('dedupe')
  await page.getByRole('button', { name: 'Agregar paso' }).click()
  await page.getByLabel('Nombre del pipeline').fill('dedupe-only')
  await page.getByLabel('Dataset del pipeline').selectOption({ label: datasetName })
  await page.getByRole('button', { name: 'Guardar pipeline' }).click()
  await page
    .getByLabel('Pipeline', { exact: true })
    .selectOption({ label: 'dedupe-only (1 paso)' })
  await page.locator('#clean-dataset').selectOption({ label: datasetName })
  await page.locator('#clean-version').selectOption({ label: 'v1' })
  await page.getByRole('button', { name: 'Ejecutar pipeline' }).click()
  await page.getByRole('link', { name: /Seguir tarea/ }).click()
  await expect(page.getByText('Completado').first()).toBeVisible({ timeout: 60_000 })

  // train
  await page.goto('/training')
  await page.locator('#train-dataset').selectOption({ label: datasetName })
  await page.locator('#train-version').selectOption({ index: 1 })
  await page.getByLabel('Columna objetivo').fill('churned')
  await page.getByLabel('Algoritmo').selectOption('random_forest')
  await page.getByRole('button', { name: 'Iniciar entrenamiento' }).click()
  await page.getByRole('link', { name: /Seguir tarea/ }).click()
  await expect(page.getByText('Completado').first()).toBeVisible({ timeout: 90_000 })

  // predict
  await page.goto('/inference')
  await page.getByLabel('Modelo').selectOption({ index: 1 })
  await page
    .getByLabel('Filas (arreglo JSON)')
    .fill('[{"age": 30, "income": 40000, "segment": "basic"}]')
  await page.getByRole('button', { name: 'Predecir' }).click()
  await expect(page.getByTestId('predicciones')).toBeVisible()
})
