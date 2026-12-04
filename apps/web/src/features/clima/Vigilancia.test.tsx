import { render, screen } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { VIGILANCIA, type EscenarioVigilancia } from '@/lib/mock/vigilancia'
import { Vigilancia } from './Vigilancia'

describe('tarjetas de vigilancia', () => {
  it('resume los escenarios por nivel y mantiene el detalle completo al abrir una tarjeta', async () => {
    const user = userEvent.setup()
    const seleccionar = vi.fn()
    const alertas = VIGILANCIA.filter((v) => v.tipo === 'clima')
    render(<Vigilancia alertas={alertas} seleccionar={seleccionar} />)

    expect(screen.getByText('3 escenarios')).toBeInTheDocument()
    expect(screen.getByText('2 críticos')).toBeInTheDocument()
    expect(screen.getByText('Lluvias intensas')).toBeInTheDocument()
    expect(screen.getByText('Laredo · Moche · Trujillo')).toBeInTheDocument()
    expect(screen.queryByText('Prob. de emergencia')).not.toBeInTheDocument()
    await user.click(screen.getByRole('button', { name: 'Ver escenario: Lluvias intensas en el valle de Moche' }))
    expect(seleccionar).toHaveBeenCalledWith(alertas[0])
  })

  it('muestra las cifras del modelo sin inventar datos para los escenarios de ejemplo', () => {
    const alerta: EscenarioVigilancia = {
      ...VIGILANCIA[0]!,
      probabilidad: 0.73,
      clientes: 125,
      mesPico: '2026-03',
    }
    render(<Vigilancia alertas={[alerta]} seleccionar={vi.fn()} />)
    expect(screen.getByText('73 %')).toBeInTheDocument()
    expect(screen.getByText('125 clientes')).toBeInTheDocument()
    expect(screen.getByText('Pico: marzo 2026')).toBeInTheDocument()
  })

  it('explica cuándo no hay escenarios del tipo seleccionado', () => {
    render(<Vigilancia alertas={[]} seleccionar={vi.fn()} />)
    expect(screen.getByText('Sin escenarios en tu ámbito')).toBeInTheDocument()
    expect(screen.queryByRole('button')).not.toBeInTheDocument()
  })
})
