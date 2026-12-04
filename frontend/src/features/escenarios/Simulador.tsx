import { useState } from 'react'
import { Link, useSearchParams } from 'react-router-dom'
import { Encabezado, Seccion } from '@/components/Seccion'
import { Selector } from '@/components/Selector'
import { Cifra } from '@/components/Cifra'
import { Boton } from '@/components/Boton'
import { useSesion } from '@/app/sesion'
import { useCartera } from '@/app/operaciones-contexto'
import { cauceApi, type BackendSimulacionOut } from '@/lib/api/cauce'
import { formatearSoles } from '@/lib/formato'

export function Simulador() {
  const { perfil, escenario, escenarios, cambiarEscenario } = useSesion()
  const [params] = useSearchParams()
  const [elegido, setElegido] = useState(
    escenarios.some((e) => e.id === params.get('escenario')) ? params.get('escenario')! : escenario.id,
  )
  const [resultadoBackend, setResultadoBackend] = useState<BackendSimulacionOut | null>(null)
  const [evaluando, setEvaluando] = useState(false)
  const [error, setError] = useState('')
  const [eficacia, setEficacia] = useState(20)
  const cartera = useCartera()

  const configuracion = escenarios.find((e) => e.id === elegido) ?? escenario

  async function evaluar() {
    setEvaluando(true)
    setError('')
    try {
      const meses = configuracion.horizonteDias <= 30 ? 3 : configuracion.horizonteDias <= 60 ? 6 : 9
      const res = await cauceApi.simularEscenario(meses, configuracion.severidad)
      setResultadoBackend(res)
    } catch (err) {
      setError(err instanceof Error ? err.message : 'No pudimos ejecutar la simulación en el backend.')
    } finally {
      setEvaluando(false)
    }
  }

  return (
    <div className="mx-auto max-w-5xl">
      <Encabezado
        titulo="Simulador SBS"
        etiqueta={perfil.id === 'jefe' ? 'Preparación de cartera y provisiones' : 'Consulta de escenarios'}
      />
      <div className="mb-10 grid gap-8 rounded-superficie border border-divisor bg-superficie p-6 md:grid-cols-[1.4fr_1fr]">
        <div>
          <Selector
            etiqueta="Escenario a evaluar"
            valor={elegido}
            cambiar={(id) => {
              setElegido(id)
              setResultadoBackend(null)
            }}
            opciones={escenarios.map((e) => ({ valor: e.id, etiqueta: e.nombre }))}
          />
          <p className="mt-4 text-dato text-tinta-2">{configuracion.cobertura.join(' · ')}</p>
        </div>
        <div className="flex flex-wrap items-end gap-6">
          <Cifra etiqueta="Horizonte operativo" valor={`${configuracion.horizonteDias} días`} />
          <Boton variante="principal" disabled={evaluando} onClick={() => void evaluar()}>
            {evaluando ? 'Calculando SBS…' : 'Evaluar escenario'}
          </Boton>
        </div>
      </div>

      {error ? <p className="mb-6 text-dato text-critico">{error}</p> : null}

      {!resultadoBackend ? (
        <p className="py-8 text-dato text-gris">
          Selecciona un escenario y presiona Evaluar para calcular provisiones SBS y nueva mora.
        </p>
      ) : (
        <>
          <Seccion
            titulo="Impacto financiero SBS (Res. 11356-2008)"
            acciones={
              perfil.id === 'jefe' ? (
                <Boton
                  variante="principal"
                  disabled={escenario.id === elegido}
                  onClick={() => cambiarEscenario(elegido)}
                >
                  {escenario.id === elegido ? 'Escenario activo' : 'Usar este escenario'}
                </Boton>
              ) : undefined
            }
          >
            <div className="grid gap-8 sm:grid-cols-4">
              <Cifra etiqueta="Provisión requerida" valor={formatearSoles(resultadoBackend.provision_requerida_total)} />
              <Cifra etiqueta="Gasto en provisiones" valor={formatearSoles(resultadoBackend.gasto_provisiones_total)} acento />
              <Cifra etiqueta="Nueva mora > 30d" valor={formatearSoles(resultadoBackend.nueva_mora_30d_total)} />
              <Cifra etiqueta="Clientes críticos" valor={resultadoBackend.clientes_criticos} />
            </div>
          </Seccion>

          <Seccion titulo="Intervención preventiva hipotética">
            <label className="block max-w-md text-dato text-tinta-2">
              Eficacia supuesta: {eficacia} %
              <input
                aria-label="Eficacia supuesta"
                type="range"
                min={0}
                max={50}
                step={5}
                value={eficacia}
                onChange={(e) => setEficacia(Number(e.target.value))}
                className="mt-4 block w-full accent-rojo"
              />
            </label>
            <div className="mt-7 grid gap-7 sm:grid-cols-2">
              <Cifra
                etiqueta="Gasto de provisiones evitable"
                valor={formatearSoles((resultadoBackend.gasto_provisiones_total * eficacia) / 100)}
              />
              <Cifra
                etiqueta="Gasto restante"
                valor={formatearSoles(resultadoBackend.gasto_provisiones_total * (1 - eficacia / 100))}
              />
            </div>
          </Seccion>

          <Seccion
            titulo="Priorización Pareto (Mayor gasto de provisiones)"
            acciones={
              <Link to="/cartera" className="text-dato text-tinta-2 hover:text-white">
                Ver cartera
              </Link>
            }
          >
            <div className="overflow-x-auto">
              <table className="w-full text-left text-dato">
                <thead>
                  <tr className="border-b border-divisor text-meta text-gris">
                    <th className="py-3 pr-4">Cliente</th>
                    <th className="py-3 pr-4">Distrito</th>
                    <th className="py-3 pr-4">Días proj.</th>
                    <th className="py-3 pr-4">Calif. proj.</th>
                    <th className="py-3 pr-4">Provisión req.</th>
                    <th className="py-3">Gasto prov.</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-divisor">
                  {resultadoBackend.top_pareto.map((c) => (
                    <tr key={c.cliente_id}>
                      <td className="py-3 pr-4">
                        <Link to={`/cartera/${c.cliente_id}`} className="text-white hover:underline">
                          {c.nombre}
                        </Link>
                      </td>
                      <td className="py-3 pr-4 text-tinta-2">{c.distrito}</td>
                      <td className="cifra py-3 pr-4 text-white">{c.dias_atraso_proyectado} d</td>
                      <td className="py-3 pr-4 uppercase text-tinta-2">{c.calificacion_proyectada}</td>
                      <td className="cifra py-3 pr-4 text-white">{formatearSoles(c.provision_requerida)}</td>
                      <td className="cifra py-3 font-semibold text-rojo">{formatearSoles(c.gasto_provisiones)}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </Seccion>
        </>
      )}
      <p className="text-meta text-gris">
        Simulación sobre {cartera.length} clientes usando tablas fijas SBS (Res. 11356-2008, sin procíclica).
      </p>
    </div>
  )
}
