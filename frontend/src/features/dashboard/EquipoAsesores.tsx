import { useCallback, useId, useRef, useState } from 'react'
import { Link } from 'react-router-dom'
import { ArrowUpRightIcon as ArrowUpRight, CaretRightIcon as ChevronRight } from '@phosphor-icons/react'
import { PanelLateral } from '@/components/PanelLateral'
import { Avatar } from '@/components/Avatar'
import { NIVELES } from '@/components/Semaforo'
import { Seccion } from '@/components/Seccion'
import type { NivelRiesgo } from '@/lib/api/types'
import { ASESORES, DISPONIBILIDAD, ORDEN_RIESGO, type AsesorResumen } from '@/lib/mock/equipo'
import { formatearSoles } from '@/lib/formato'
import { useCartera } from '@/app/operaciones-contexto'

const TONOS: Record<NivelRiesgo, { activo: string; reposo: string; card: string }> = {
  critico: {
    activo: 'border-critico/25 bg-critico/12 text-critico',
    reposo: 'border-transparent bg-critico/4 text-tinta-2 hover:bg-critico/8',
    card: 'border-l-critico/55 hover:border-l-critico/80',
  },
  vulnerable: {
    activo: 'border-vulnerable/25 bg-vulnerable/12 text-vulnerable',
    reposo: 'border-transparent bg-vulnerable/4 text-tinta-2 hover:bg-vulnerable/8',
    card: 'border-l-vulnerable/55 hover:border-l-vulnerable/80',
  },
  expuesto: {
    activo: 'border-expuesto/25 bg-expuesto/12 text-expuesto',
    reposo: 'border-transparent bg-expuesto/4 text-tinta-2 hover:bg-expuesto/8',
    card: 'border-l-expuesto/55 hover:border-l-expuesto/80',
  },
  bajo: {
    activo: 'border-bajo/25 bg-bajo/12 text-bajo',
    reposo: 'border-transparent bg-bajo/4 text-tinta-2 hover:bg-bajo/8',
    card: 'border-l-bajo/55 hover:border-l-bajo/80',
  },
}

export function EquipoAsesores() {
  const cartera = useCartera()
  const [seleccionado, setSeleccionado] = useState<AsesorResumen | null>(null)
  const [soloDisponibles, setSoloDisponibles] = useState(false)
  const cerrar = useCallback(() => setSeleccionado(null), [])
  const visibles = ASESORES.filter((a) => !soloDisponibles || a.disponibilidad === 'disponible')

  return (
    <Seccion
      titulo="Equipo de asesores"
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
      {seleccionado ? <ClientesAsesor key={seleccionado.id} asesor={seleccionado} cerrar={cerrar} /> : null}
    </Seccion>
  )
}

function ClientesAsesor({ asesor, cerrar }: { asesor: AsesorResumen; cerrar: () => void }) {
  const [nivel, setNivel] = useState<NivelRiesgo>('critico')
  const id = useId()
  const tabs = useRef<(HTMLButtonElement | null)[]>([])
  const clientes = useCartera().filter((c) => c.asesor === asesor.nombre)
  const totalSaldo = clientes.reduce((s, c) => s + c.saldoCapital, 0)
  const libres = asesor.capacidadSemanal - asesor.contactosProgramados
  const grupo = clientes.filter((c) => c.nivelRiesgo === nivel)

  return (
    <PanelLateral imagen={asesor.avatar} titulo={asesor.nombre} subtitulo={asesor.agencia} cerrar={cerrar}>
      <dl className="mb-8 grid grid-cols-3 gap-3 border-b border-divisor pb-6">
        {[
          ['Clientes asignados', clientes.length],
          ['Cupos libres', libres],
          ['Saldo asignado', formatearSoles(totalSaldo)],
        ].map(([etiqueta, valor]) => (
          <div key={etiqueta}>
            <dt className="flex min-h-9 items-start text-meta text-gris">{etiqueta}</dt>
            <dd className="numero mt-2 text-subtitulo sm:text-seccion">{valor}</dd>
          </div>
        ))}
      </dl>
      <div role="tablist" aria-label="Nivel de riesgo" className="mb-6 grid grid-cols-4 gap-1 rounded-xl bg-superficie p-1">
        {ORDEN_RIESGO.map((n, i) => (
          <button
            key={n}
            ref={(elemento) => { tabs.current[i] = elemento }}
            role="tab"
            type="button"
            id={`${id}-tab-${n}`}
            aria-selected={nivel === n}
            aria-controls={`${id}-clientes`}
            tabIndex={nivel === n ? 0 : -1}
            onClick={() => setNivel(n)}
            onKeyDown={(e) => {
              let siguiente: number
              if (e.key === 'ArrowRight') siguiente = (i + 1) % 4
              else if (e.key === 'ArrowLeft') siguiente = (i + 3) % 4
              else if (e.key === 'Home') siguiente = 0
              else if (e.key === 'End') siguiente = 3
              else return
              e.preventDefault()
              setNivel(ORDEN_RIESGO[siguiente])
              tabs.current[siguiente]?.focus()
            }}
            className={`flex min-h-12 flex-wrap items-center justify-center gap-1 rounded-lg border px-1.5 py-2 text-meta transition-colors ${nivel === n ? TONOS[n].activo : TONOS[n].reposo}`}
          >
            {NIVELES[n].etiqueta}
            <span className={`cifra ml-0.5 ${NIVELES[n].texto}`}>{clientes.filter((c) => c.nivelRiesgo === n).length}</span>
          </button>
        ))}
      </div>
      <div id={`${id}-clientes`} role="tabpanel" aria-labelledby={`${id}-tab-${nivel}`} tabIndex={0}>
        {grupo.length === 0 ? (
          <p className="rounded-superficie border border-dashed border-divisor px-5 py-10 text-center text-dato text-gris">Sin clientes en este nivel.</p>
        ) : (
          <ul className="grid gap-3 sm:grid-cols-2">
            {grupo.map((c) => (
              <li key={c.clienteId}>
                <Link to={`/cartera/${c.clienteId}`} onClick={cerrar} className={`group flex h-full flex-col rounded-superficie border border-white/10 border-l-[3px] bg-[#272727] p-5 text-tinta transition-colors hover:bg-[#303030] ${TONOS[nivel].card}`}>
                  <span className="flex items-start justify-between gap-3">
                    <span className="text-dato font-semibold">{c.negocio}</span>
                    <ChevronRight size={16} className="mt-0.5 shrink-0 text-tinta-2" aria-hidden />
                  </span>
                  <span className="mt-2 text-meta text-tinta-2">{c.distrito}, {c.provincia}</span>
                  <span className="mt-5 text-meta text-tinta-2">Deuda pendiente</span>
                  <span className="cifra mt-1 text-subtitulo font-semibold">{formatearSoles(c.saldoCapital)}</span>
                </Link>
              </li>
            ))}
          </ul>
        )}
      </div>
    </PanelLateral>
  )
}
