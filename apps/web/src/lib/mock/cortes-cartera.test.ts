import { CORTE_INICIAL, OPCIONES_CORTE, obtenerCorteCartera } from './cortes-cartera'
import { obtenerIndicadores } from './indicadores'

for (const opcion of OPCIONES_CORTE) {
  it(`corte mensual consistente: ${opcion.etiqueta}`, () => {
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

it('diciembre conserva los indicadores de los escenarios existentes', () => {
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
