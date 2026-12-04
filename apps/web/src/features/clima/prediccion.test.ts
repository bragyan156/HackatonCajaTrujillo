import { formatearVentana } from './prediccion'

describe('ventana estimada', () => {
  it('dentro de un mes muestra el mes una vez', () => {
    expect(formatearVentana('2026-12-21', '2026-12-29')).toBe('21 al 29 dic')
  })

  it('si cruza de mes muestra ambos meses', () => {
    expect(formatearVentana('2026-12-28', '2027-01-03')).toBe('28 dic al 3 ene')
  })
})
