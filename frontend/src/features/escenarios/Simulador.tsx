import { useState } from 'react'
import { Link, useSearchParams } from 'react-router-dom'
import { Encabezado, Seccion } from '@/components/Seccion'
import { Selector } from '@/components/Selector'
import { Cifra } from '@/components/Cifra'
import { Boton } from '@/components/Boton'
import { Semaforo } from '@/components/Semaforo'
import { useSesion } from '@/app/sesion'
import { useCartera } from '@/app/operaciones-contexto'
import { riesgoDemo } from '@/lib/riesgo-demo'
import { CARTERA } from '@/lib/mock/cartera'
import { formatearPorcentaje, formatearSoles } from '@/lib/formato'

export function Simulador() {
  const { perfil, escenario, escenarios, cambiarEscenario } = useSesion()
  const [params] = useSearchParams()
  const [elegido, setElegido] = useState(escenarios.some((e) => e.id === params.get('escenario')) ? params.get('escenario')! : escenario.id)
  const [resultado, setResultado] = useState<string | null>(null)
  const cartera = useCartera()
  const configuracion = escenarios.find((e) => e.id === elegido) ?? escenario
  const simulacion = resultado ? escenarios.find((e) => e.id === resultado) : null
  const clientes = simulacion ? CARTERA.filter((c) => perfil.id === 'jefe' || c.asesor === perfil.nombre).map((c) => riesgoDemo(c, simulacion.severidad)) : []
  const perdida = clientes.reduce((s, c) => s + c.perdidaProxy, 0)
  const saldo = clientes.filter((c) => ['critico', 'vulnerable'].includes(c.nivelRiesgo)).reduce((s, c) => s + c.saldoCapital, 0)
  const [eficacia, setEficacia] = useState(20)

  return (
    <div className="mx-auto max-w-5xl">
      <Encabezado titulo="Simulador" etiqueta={perfil.id === 'jefe' ? 'Preparación de cartera' : 'Consulta de escenarios'} />
      <div className="mb-10 grid gap-8 rounded-superficie border border-divisor bg-superficie p-6 md:grid-cols-[1.4fr_1fr]">
        <div><Selector etiqueta="Escenario a evaluar" valor={elegido} cambiar={(id) => { setElegido(id); setResultado(null) }} opciones={escenarios.map((e) => ({ valor: e.id, etiqueta: e.nombre }))} /><p className="mt-4 text-dato text-tinta-2">{configuracion.cobertura.join(' · ')}</p></div>
        <div className="flex flex-wrap items-end gap-6"><Cifra etiqueta="Horizonte operativo" valor={`${configuracion.horizonteDias} días`} /><Boton variante="principal" onClick={() => setResultado(elegido)}>Evaluar escenario</Boton></div>
      </div>
      {!simulacion ? <p className="py-8 text-dato text-gris">Selecciona un escenario para comparar sus resultados.</p> : (
        <>
          <Seccion titulo="Resultado de la simulación" acciones={perfil.id === 'jefe' ? <Boton variante="principal" disabled={escenario.id === resultado} onClick={() => cambiarEscenario(resultado!)}>{escenario.id === resultado ? 'Escenario activo' : 'Usar este escenario'}</Boton> : undefined}>
            <div className="grid gap-8 sm:grid-cols-3"><Cifra etiqueta="Saldo prioritario" valor={formatearSoles(saldo)} /><Cifra etiqueta="Pérdida potencial proxy" valor={formatearSoles(perdida)} /><Cifra etiqueta="Clientes evaluados" valor={clientes.length} /></div>
          </Seccion>
          <Seccion titulo="Intervención hipotética">
            <label className="block max-w-md text-dato text-tinta-2">Eficacia supuesta: {eficacia} %<input aria-label="Eficacia supuesta" type="range" min={0} max={50} step={5} value={eficacia} onChange={(e) => setEficacia(Number(e.target.value))} className="mt-4 block w-full accent-rojo" /></label>
            <div className="mt-7 grid gap-7 sm:grid-cols-2"><Cifra etiqueta="Pérdida potencial evitable" valor={formatearSoles(perdida * eficacia / 100)} /><Cifra etiqueta="Pérdida restante" valor={formatearSoles(perdida * (1 - eficacia / 100))} /></div>
          </Seccion>
          <Seccion titulo="Clientes del escenario" acciones={<Link to="/cartera" className="text-dato text-tinta-2 hover:text-white">Ver cartera</Link>}>
            <ul className="divide-y divide-divisor">{clientes.sort((a, b) => b.perdidaProxy - a.perdidaProxy).map((c) => <li key={c.clienteId} className="flex flex-wrap items-center justify-between gap-4 py-4"><Link to={`/cartera/${c.clienteId}`} className="min-w-0 text-dato text-white hover:underline">{c.negocio}</Link><div className="flex items-center gap-4"><Semaforo nivel={c.nivelRiesgo} /><span className="cifra text-dato text-tinta-2">{formatearPorcentaje(c.probAtraso30)}</span></div></li>)}</ul>
          </Seccion>
        </>
      )}
      <p className="text-meta text-gris">Simulación de {cartera.length} clientes. Reglas ilustrativas; no es inferencia del modelo ni ahorro observado.</p>
    </div>
  )
}
