import { expect, test } from '../fixtures/sesion'

test('julio no incluye puntos futuros en el gráfico', async ({ page }) => {
  await page.goto('/dashboard')
  await page.getByRole('combobox', { name: 'Mes de corte' }).click()
  await expect(page.getByRole('option')).toHaveCount(6)
  await page.getByRole('option', { name: 'Julio 2026', exact: true }).click()
  const grafico = page.getByRole('img', { name: 'Saldo pendiente hasta julio 2026' })
  await expect(grafico.locator('circle')).toHaveCount(1)
  await expect(grafico.getByText('Ago', { exact: true })).toHaveCount(0)
  await expect(page.getByRole('region', { name: 'Indicadores de cartera' })).toContainText('S/ 103.2 M')
})

test('el mes de corte respeta el escenario activado en el simulador', async ({ page }) => {
  await page.goto('/escenarios')
  await page.getByRole('combobox', { name: 'Escenario a evaluar', exact: true }).click()
  await page.getByRole('option', { name: 'Sin evento climático', exact: true }).click()
  await page.getByRole('button', { name: 'Evaluar escenario', exact: true }).click()
  await page.getByRole('button', { name: 'Usar este escenario' }).click()
  await page.goto('/dashboard')
  const indicadores = page.getByRole('region', { name: 'Indicadores de cartera' })
  await expect(indicadores).toContainText('S/ 6.9 M')
  await page.getByRole('combobox', { name: 'Mes de corte' }).click()
  await page.getByRole('option', { name: 'Octubre 2026', exact: true }).click()
  await expect(indicadores).toContainText('S/ 105.8 M')
  await expect(indicadores).toContainText('S/ 5.5 M')
})
