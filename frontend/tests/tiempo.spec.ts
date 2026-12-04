import { expect, test } from '@playwright/test'
import { CORTE_INICIAL, OPCIONES_CORTE, obtenerCorteCartera } from '../src/lib/mock/cortes-cartera'
import { obtenerIndicadores } from '../src/lib/mock/indicadores'

for (const opcion of OPCIONES_CORTE) {
  test(`corte mensual consistente: ${opcion.etiqueta}`, () => {
    const datos = obtenerCorteCartera(opcion.valor)
    expect(datos.creditos).toBe(10_000)
    expect(datos.evolucion.at(-1)!.y).toBe(datos.carteraTotal)
    expect(datos.saldoConAtraso).toBeLessThanOrEqual(datos.carteraTotal)
    for (const severidad of ['normal', 'moderado', 'fuerte'] as const) {
      const escenario = obtenerCorteCartera(opcion.valor, severidad)
      expect(escenario.distribucion.reduce((s, d) => s + d.clientes, 0)).toBe(datos.creditos)
      expect(escenario.distribucion.every((d) => Number.isInteger(d.clientes) && d.clientes >= 0)).toBe(true)
      expect(escenario.saldoExpuesto).toBeLessThanOrEqual(datos.carteraTotal)
      expect(escenario.carteraTotal).toBe(datos.carteraTotal)
      expect(escenario.saldoConAtraso).toBe(datos.saldoConAtraso)
    }
  })
}

test('diciembre conserva los indicadores de los escenarios existentes', () => {
  for (const severidad of ['normal', 'moderado', 'fuerte'] as const) {
    const nuevo = obtenerCorteCartera(CORTE_INICIAL, severidad)
    const anterior = obtenerIndicadores('todas', severidad)
    expect(nuevo.carteraTotal).toBe(anterior.carteraTotal)
    expect(nuevo.saldoConAtraso).toBe(anterior.saldoConAtraso)
    expect(nuevo.saldoExpuesto).toBe(anterior.saldoExpuesto)
    expect(nuevo.distribucion).toEqual(anterior.distribucion.map(({ nivel, clientes }) => ({ nivel, clientes })))
  }
  expect(() => obtenerCorteCartera('2030-01')).toThrow('Corte de cartera no disponible')
})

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
