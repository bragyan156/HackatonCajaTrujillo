import { useSearchParams } from 'react-router'
import { FileTextIcon, MagnifyingGlassIcon, UsersIcon } from '@phosphor-icons/react'
import { Encabezado } from '@/components/Seccion'
import { Selector } from '@/components/Selector'
import { Semaforo, NIVELES } from '@/components/Semaforo'
import { PanelLateral } from '@/components/PanelLateral'
import { Vacio } from '@/components/Estados'
import { useCartera } from '@/app/operaciones-contexto'
import { formatearSoles } from '@/lib/formato'
import { DetalleExpediente } from './ExpedienteCliente'
import type { ClienteCartera } from '@/lib/api/types'
import { Boton } from '@/components/Boton'
import { EstadoGestion } from '@/components/EstadoGestion'

function AbrirExpediente({ cliente, abrir }: { cliente: ClienteCartera; abrir: () => void }) {
  return (
    <button
      type="button"
      onClick={abrir}
      aria-label={`Abrir expediente de ${cliente.negocio}`}
      title={`Abrir expediente de ${cliente.negocio}`}
      className="inline-flex size-11 items-center justify-center rounded-control border border-divisor text-tinta-2 transition-colors hover:border-divisor-alto hover:bg-hover hover:text-white"
    >
      <FileTextIcon size={20} aria-hidden />
    </button>
  )
}

export function Cartera() {
  const cartera = useCartera()
  const [parametros, setParametros] = useSearchParams()
  const buscar = parametros.get('buscar') ?? ''
  const nivel = parametros.get('riesgo') ?? 'todos'
  const agencia = parametros.get('agencia') ?? 'todas'
  const clienteId = parametros.get('cliente')
  function filtrar(campo: string, valor: string) {
    const nuevos = new URLSearchParams(parametros)
    if (valor) nuevos.set(campo, valor)
    else nuevos.delete(campo)
    nuevos.delete('cliente')
    nuevos.delete('tab')
    nuevos.delete('seccion')
    setParametros(nuevos, { replace: true })
  }
  function abrir(cliente: ClienteCartera) {
    const nuevos = new URLSearchParams(parametros)
    nuevos.set('cliente', cliente.clienteId)
    nuevos.delete('tab')
    nuevos.delete('seccion')
    setParametros(nuevos)
  }
  function cerrar() {
    const nuevos = new URLSearchParams(parametros)
    nuevos.delete('cliente')
    nuevos.delete('tab')
    nuevos.delete('seccion')
    setParametros(nuevos, { replace: true })
  }
  const visibles = cartera.filter((c) =>
    (nivel === 'todos' || c.nivelRiesgo === nivel)
    && (agencia === 'todas' || c.agencia === agencia)
    && `${c.negocio} ${c.clienteId} ${c.distrito}`.toLocaleLowerCase('es').includes(buscar.toLocaleLowerCase('es')),
  )
  const agencias = [...new Set(cartera.map((c) => c.agencia))]
  const seleccionado = visibles.find((c) => c.clienteId === clienteId)
  const hayFiltros = Boolean(buscar) || nivel !== 'todos' || agencia !== 'todas'

  return (
    <div className="mx-auto max-w-6xl">
      <Encabezado titulo="Cartera" etiqueta={`${visibles.length} clientes · ${formatearSoles(visibles.reduce((s, c) => s + c.saldoCapital, 0))}`} />
      <div className="grid items-end gap-4 rounded-superficie border border-divisor bg-superficie p-4 sm:p-5 md:grid-cols-[1.4fr_1fr_1fr]">
        <label className="block text-meta text-tinta-2">Buscar negocio o cliente<span className="relative mt-2 block"><MagnifyingGlassIcon className="absolute top-3.5 left-3 size-4 text-gris" aria-hidden /><input className="campo pl-10" aria-label="Buscar negocio o cliente" value={buscar} onChange={(e) => filtrar('buscar', e.target.value)} placeholder="Nombre, lugar o código" /></span></label>
        <Selector etiqueta="Agencia de cartera" valor={agencia} cambiar={(v) => filtrar('agencia', v)} opciones={[{ valor: 'todas', etiqueta: 'Todas las agencias' }, ...agencias.map((a) => ({ valor: a, etiqueta: a }))]} />
        <Selector etiqueta="Riesgo de cartera" valor={nivel} cambiar={(v) => filtrar('riesgo', v)} opciones={[{ valor: 'todos', etiqueta: 'Todos los niveles' }, ...Object.entries(NIVELES).map(([valor, n]) => ({ valor, etiqueta: n.etiqueta }))]} />
      </div>
      <div className="mb-5 mt-3 flex min-h-11 flex-wrap items-center justify-between gap-x-4 gap-y-2">
        <p aria-live="polite" aria-atomic="true" className="text-meta text-gris">
          {visibles.length} de {cartera.length} clientes
        </p>
        {hayFiltros && visibles.length > 0 ? (
          <Boton type="button" variante="discreto" tamano="compacto" onClick={() => setParametros({})}>Restablecer filtros</Boton>
        ) : null}
      </div>
      {visibles.length === 0 ? <Vacio icono={UsersIcon} titulo="Sin clientes para estos filtros" descripcion="Prueba otra búsqueda o restablece los filtros." accion={<Boton type="button" onClick={() => setParametros({})}>Restablecer filtros</Boton>} /> : (
        <>
          <div className="grid gap-3 sm:grid-cols-2 lg:hidden">
            {visibles.map((c) => (
              <article key={c.clienteId} className="relative rounded-superficie border border-divisor bg-superficie p-5">
                <span className={`absolute inset-y-3 left-0 w-[3px] rounded-r-sm ${NIVELES[c.nivelRiesgo].fondo}`} aria-hidden />
                <div className="flex items-start justify-between gap-3">
                  <div className="min-w-0">
                    <h2 className="text-dato font-medium text-white">{c.negocio}</h2>
                    <p className="mt-1 text-meta text-gris">{c.clienteId} · {c.distrito}</p>
                  </div>
                  <AbrirExpediente cliente={c} abrir={() => abrir(c)} />
                </div>
                <div className="mt-4 flex flex-wrap items-center justify-between gap-3">
                  <Semaforo nivel={c.nivelRiesgo} />
                  <span className="cifra text-dato text-white">{formatearSoles(c.saldoCapital)}</span>
                </div>
                <p className="mt-2 text-meta text-gris">{c.asesor}</p>
              </article>
            ))}
          </div>
          <div className="hidden overflow-x-auto rounded-superficie border border-divisor lg:block">
            <table className="w-full min-w-[760px] text-left text-dato">
              <caption className="sr-only">Clientes de cartera</caption>
              <thead className="border-b border-divisor bg-superficie text-meta text-gris">
                <tr>{['Negocio', 'Riesgo', 'Asesor', 'Deuda pendiente', 'Expediente'].map((t) => <th key={t} scope="col" className={`px-4 py-4 font-medium ${t === 'Expediente' ? 'text-center' : ''}`}>{t}</th>)}</tr>
              </thead>
              <tbody>{visibles.map((c) => (
                <tr key={c.clienteId} className="border-b border-divisor last:border-0 hover:bg-superficie">
                  <td className="relative px-4 py-5">
                    <span className={`absolute inset-y-3 left-0 w-[3px] rounded-r-sm ${NIVELES[c.nivelRiesgo].fondo}`} aria-hidden />
                    <span className="font-medium text-white">{c.negocio}</span>
                    <span className="mt-1 block text-meta text-gris">{c.clienteId} · {c.distrito}</span>
                  </td>
                  <td className="px-4 py-5"><Semaforo nivel={c.nivelRiesgo} /></td>
                  <td className="px-4 py-5 text-tinta-2">{c.asesor}</td>
                  <td className="cifra px-4 py-5 text-white">{formatearSoles(c.saldoCapital)}</td>
                  <td className="px-4 py-5 text-center"><AbrirExpediente cliente={c} abrir={() => abrir(c)} /></td>
                </tr>
              ))}</tbody>
            </table>
          </div>
        </>
      )}
      {seleccionado ? (
        <PanelLateral titulo={seleccionado.negocio} subtitulo={`Expediente · ${seleccionado.clienteId}`} insignias={<><Semaforo nivel={seleccionado.nivelRiesgo} /><EstadoGestion estado={seleccionado.estadoGestion} /></>} cerrar={cerrar}>
          <DetalleExpediente key={seleccionado.clienteId} cliente={seleccionado} compacto />
        </PanelLateral>
      ) : null}
    </div>
  )
}
