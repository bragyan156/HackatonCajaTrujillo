import { useCallback, useState } from 'react'
import { ArrowUpRightIcon as ArrowUpRight } from '@phosphor-icons/react'
import { PanelLateral } from '@/components/PanelLateral'
import { Avatar } from '@/components/Avatar'
import { Seccion } from '@/components/Seccion'
import { ASESORES, DISPONIBILIDAD, type AsesorResumen } from '@/lib/mock/equipo'
import { useCartera } from '@/app/operaciones-contexto'
import { ClientesPorRiesgo } from './ClientesPorRiesgo'
import { ResumenClientesAsesor } from './ResumenClientesAsesor'

/** `agencia` limits the list to the advisors of the agency chosen on the map. */
export function EquipoAsesores({ agencia }: { agencia?: string } = {}) {
  const cartera = useCartera()
  const [seleccionado, setSeleccionado] = useState<AsesorResumen | null>(null)
  const [soloDisponibles, setSoloDisponibles] = useState(false)
  const cerrar = useCallback(() => setSeleccionado(null), [])
  const visibles = ASESORES.filter(
    (a) => (!agencia || a.agencia === agencia) && (!soloDisponibles || a.disponibilidad === 'disponible'),
  )

  return (
    <Seccion
      titulo="Equipo de asesores"
      descripcion={agencia ? `Asesores de la agencia ${agencia}, elegida en el mapa.` : undefined}
      acciones={
        <label className="flex cursor-pointer items-center gap-2 text-dato text-tinta-2">
          <input type="checkbox" checked={soloDisponibles} onChange={(e) => setSoloDisponibles(e.target.checked)} className="size-4 accent-rojo" />
          Solo disponibles
        </label>
      }
    >
      <ul aria-label="Asesores de la zona" className="grid gap-4 sm:grid-cols-2 xl:grid-cols-4">
            {visibles.map((a) => {
               const clientes = cartera.filter((c) => c.asesor === a.nombre)
              const estado = DISPONIBILIDAD[a.disponibilidad]
              const criticos = clientes.filter((c) => c.nivelRiesgo === 'critico').length
              const vulnerables = clientes.filter((c) => c.nivelRiesgo === 'vulnerable').length
              return (
                <li key={a.id}>
                  <button type="button" aria-label={`Ver clientes de ${a.nombre}`} aria-haspopup="dialog" onClick={() => setSeleccionado(a)} className="group flex h-full w-full flex-col rounded-superficie border border-divisor bg-superficie p-5 text-left transition-colors hover:border-tinta-2 hover:bg-superficie-alta">
                    <span className="flex w-full items-start gap-3">
                      <span className="relative inline-flex shrink-0">
                        <Avatar src={a.avatar} nombre={a.nombre} />
                        <span role="img" aria-label={estado.texto} title={estado.texto} className={`absolute -right-0.5 -bottom-0.5 size-3.5 rounded-full border-[3px] border-superficie bg-current ${estado.color}`} />
                      </span>
                      <span className="min-w-0 flex-1">
                        <span className="block font-titulo text-dato font-semibold text-white">{a.nombre}</span>
                        <span className="mt-1 block text-meta text-tinta-2">{a.agencia}</span>
                      </span>
                      <ArrowUpRight size={16} className="shrink-0 text-gris group-hover:text-white" aria-hidden />
                    </span>
                    <span className="mt-5 flex w-full flex-wrap gap-x-3 gap-y-1 text-meta">
                      {criticos > 0 ? <span className="text-critico">{criticos} {criticos === 1 ? 'crítico' : 'críticos'}</span> : null}
                      {vulnerables > 0 ? <span className="text-vulnerable">{vulnerables} {vulnerables === 1 ? 'vulnerable' : 'vulnerables'}</span> : null}
                      {criticos + vulnerables === 0 ? <span className="text-gris">Sin clientes prioritarios</span> : null}
                    </span>
                  </button>
                </li>
              )
            })}
      </ul>
      {visibles.length === 0 ? <p className="text-dato text-tinta-2">No hay asesores {soloDisponibles ? 'disponibles ' : ''}en esta agencia.</p> : null}
      {seleccionado ? <ClientesAsesor key={seleccionado.id} asesor={seleccionado} cerrar={cerrar} /> : null}
    </Seccion>
  )
}

function ClientesAsesor({ asesor, cerrar }: { asesor: AsesorResumen; cerrar: () => void }) {
  const clientes = useCartera().filter((c) => c.asesor === asesor.nombre)

  return (
    <PanelLateral imagen={asesor.avatar} titulo={asesor.nombre} subtitulo={asesor.agencia} cerrar={cerrar}>
      <ResumenClientesAsesor clientes={clientes} />
      <ClientesPorRiesgo clientes={clientes} rutaCliente={(c) => `/cartera/${c.clienteId}`} alAbrir={cerrar} />
    </PanelLateral>
  )
}
