import { useId, useRef, useState } from 'react'
import { Link } from 'react-router-dom'
import { BellRingingIcon, CaretRightIcon as ChevronRight } from '@phosphor-icons/react'
import { NIVELES } from '@/components/Semaforo'
import { ORDEN_RIESGO } from '@/lib/mock/equipo'
import { formatearSoles } from '@/lib/formato'
import type { ClienteCartera, NivelRiesgo } from '@/lib/api/types'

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

export function ClientesPorRiesgo({ clientes, rutaCliente, alAbrir }: {
  clientes: ClienteCartera[]
  rutaCliente: (cliente: ClienteCartera) => string
  alAbrir?: () => void
}) {
  const [nivel, setNivel] = useState<NivelRiesgo>('critico')
  const [soloPendientes, setSoloPendientes] = useState(false)
  const id = useId()
  const tabs = useRef<(HTMLButtonElement | null)[]>([])
  const activos = clientes.filter((cliente) => cliente.estadoGestion !== 'cerrado')
  const filtrados = activos.filter((cliente) => !soloPendientes || cliente.estadoGestion === 'pendiente' || cliente.estadoGestion === 'asignado')
  const grupo = filtrados.filter((cliente) => cliente.nivelRiesgo === nivel)
  const visitasPrioritarias = new Set(activos.filter((cliente) => cliente.nivelRiesgo === 'critico').map((cliente) => cliente.clienteId))

  return (
    <>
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
            <span className={`cifra ml-0.5 ${NIVELES[n].texto}`}>{filtrados.filter((c) => c.nivelRiesgo === n).length}</span>
          </button>
        ))}
      </div>
      <div className="mb-4 flex justify-start">
        <label className="flex min-h-10 cursor-pointer items-center gap-2.5 text-dato font-medium text-tinta">
          <input
            type="checkbox"
            checked={soloPendientes}
            onChange={(evento) => setSoloPendientes(evento.target.checked)}
            className="size-4 accent-rojo"
          />
          Solo pendientes
        </label>
      </div>
      <div id={`${id}-clientes`} role="tabpanel" aria-labelledby={`${id}-tab-${nivel}`} tabIndex={0}>
        {grupo.length === 0 ? (
          <p className="rounded-superficie border border-dashed border-divisor px-5 py-10 text-center text-dato text-gris">
            {filtrados.length === 0 ? 'No hay clientes con esta gestión.' : 'Sin clientes en este nivel.'}
          </p>
        ) : (
          <ul className="grid gap-3 sm:grid-cols-2">
            {grupo.map((c) => (
              <li key={c.clienteId}>
                <Link to={rutaCliente(c)} onClick={alAbrir} className={`group flex h-full flex-col rounded-superficie border border-white/10 border-l-[3px] bg-[#272727] p-5 text-tinta transition-colors hover:bg-[#303030] ${TONOS[nivel].card}`}>
                  <span className="flex items-start justify-between gap-3">
                    <span className="text-dato font-semibold">{c.negocio}</span>
                    <span className="flex shrink-0 items-center gap-2">
                      {visitasPrioritarias.has(c.clienteId) ? (
                        <span title="Visita prioritaria" aria-label="Visita prioritaria" className="campana-alerta text-vulnerable">
                          <BellRingingIcon size={22} weight="duotone" aria-hidden />
                        </span>
                      ) : null}
                      <ChevronRight size={16} className="mt-0.5 text-tinta-2" aria-hidden />
                    </span>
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
    </>
  )
}
