import { Link, useSearchParams } from 'react-router-dom'
import { MagnifyingGlassIcon, UsersIcon } from '@phosphor-icons/react'
import { Encabezado } from '@/components/Seccion'
import { Selector } from '@/components/Selector'
import { Semaforo, NIVELES } from '@/components/Semaforo'
import { EstadoGestion } from '@/components/EstadoGestion'
import { ClienteMini } from '@/components/ClienteMini'
import { Vacio } from '@/components/Estados'
import { useCartera } from '@/app/operaciones-contexto'
import { formatearSoles } from '@/lib/formato'

export function Cartera() {
  const cartera = useCartera()
  const [parametros, setParametros] = useSearchParams()
  const buscar = parametros.get('buscar') ?? ''
  const nivel = parametros.get('riesgo') ?? 'todos'
  const agencia = parametros.get('agencia') ?? 'todas'
  function filtrar(campo: string, valor: string) {
    const nuevos = new URLSearchParams(parametros)
    if (valor) nuevos.set(campo, valor)
    else nuevos.delete(campo)
    setParametros(nuevos, { replace: true })
  }
  const visibles = cartera.filter((c) =>
    (nivel === 'todos' || c.nivelRiesgo === nivel)
    && (agencia === 'todas' || c.agencia === agencia)
    && `${c.negocio} ${c.clienteId} ${c.distrito}`.toLocaleLowerCase('es').includes(buscar.toLocaleLowerCase('es')),
  )
  const agencias = [...new Set(cartera.map((c) => c.agencia))]

  return (
    <div className="mx-auto max-w-6xl">
      <Encabezado titulo="Cartera" etiqueta={`${visibles.length} clientes · ${formatearSoles(visibles.reduce((s, c) => s + c.saldoCapital, 0))}`} />
      <div className="mb-8 grid items-end gap-4 md:grid-cols-[1.4fr_1fr_1fr]">
        <label className="block text-meta text-tinta-2">Buscar negocio o cliente<span className="relative mt-2 block"><MagnifyingGlassIcon className="absolute top-3.5 left-3 size-4 text-gris" aria-hidden /><input className="campo pl-10" aria-label="Buscar negocio o cliente" value={buscar} onChange={(e) => filtrar('buscar', e.target.value)} placeholder="Nombre, lugar o código" /></span></label>
        <Selector etiqueta="Agencia de cartera" valor={agencia} cambiar={(v) => filtrar('agencia', v)} opciones={[{ valor: 'todas', etiqueta: 'Todas las agencias' }, ...agencias.map((a) => ({ valor: a, etiqueta: a }))]} />
        <Selector etiqueta="Riesgo de cartera" valor={nivel} cambiar={(v) => filtrar('riesgo', v)} opciones={[{ valor: 'todos', etiqueta: 'Todos los niveles' }, ...Object.entries(NIVELES).map(([valor, n]) => ({ valor, etiqueta: n.etiqueta }))]} />
      </div>
      {visibles.length === 0 ? <Vacio icono={UsersIcon} titulo="Sin clientes para estos filtros" descripcion="Prueba otra búsqueda o restablece los filtros." accion={<button type="button" onClick={() => setParametros({})} className="text-dato text-white underline">Restablecer filtros</button>} /> : (
        <>
          <div className="grid gap-3 sm:grid-cols-2 lg:hidden">{visibles.map((c) => <ClienteMini key={c.clienteId} cliente={c} />)}</div>
          <div className="hidden overflow-x-auto rounded-superficie border border-divisor lg:block">
            <table className="w-full min-w-[760px] text-left text-dato">
              <caption className="sr-only">Clientes de cartera</caption>
              <thead className="border-b border-divisor bg-superficie text-meta text-gris"><tr>{['Negocio', 'Lugar', 'Asesor', 'Deuda pendiente', 'Riesgo', 'Gestión'].map((t) => <th key={t} className="px-4 py-4 font-medium">{t}</th>)}</tr></thead>
              <tbody>{visibles.map((c) => <tr key={c.clienteId} className="border-b border-divisor last:border-0 hover:bg-superficie"><td className="px-4 py-5"><Link to={`/cartera/${c.clienteId}`} className="font-medium text-white hover:underline">{c.negocio}</Link><p className="mt-1 text-meta text-gris">{c.clienteId}</p></td><td className="px-4 py-5 text-tinta-2">{c.distrito}</td><td className="px-4 py-5 text-tinta-2">{c.asesor}</td><td className="cifra px-4 py-5 text-white">{formatearSoles(c.saldoCapital)}</td><td className="px-4 py-5"><Semaforo nivel={c.nivelRiesgo} /></td><td className="px-4 py-5"><EstadoGestion estado={c.estadoGestion} /></td></tr>)}</tbody>
            </table>
          </div>
        </>
      )}
    </div>
  )
}
