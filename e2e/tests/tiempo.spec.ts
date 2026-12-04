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

test('el mes de corte usa el escenario de referencia aunque exista una selección antigua', async ({ page }) => {
  await page.addInitScript(() => localStorage.setItem('cauce.escenario.v1', 'esc-base'))
  await page.goto('/dashboard')
  await expect(page.getByText('Escenario de referencia')).toContainText('Lluvias intensas, severidad fuerte')
  const indicadores = page.getByRole('region', { name: 'Indicadores de cartera' })
  await page.getByRole('combobox', { name: 'Mes de corte' }).click()
  await page.getByRole('option', { name: 'Octubre 2026', exact: true }).click()
  await expect(indicadores).toContainText('S/ 105.8 M')
  await expect(page.getByText('Escenario de referencia')).toContainText('Lluvias intensas, severidad fuerte')
})
