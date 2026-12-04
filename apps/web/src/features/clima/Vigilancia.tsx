import { ArrowUpRightIcon, CloudRainIcon, MapPinIcon, RoadHorizonIcon } from '@phosphor-icons/react'
import { Semaforo, NIVELES } from '@/components/Semaforo'
import { formatearEntero, formatearFechaCorta, formatearPorcentaje } from '@/lib/formato'
import type { EscenarioVigilancia } from '@/lib/mock/vigilancia'
import { etiquetaMes } from '@/features/portfolio/cargar'

export function Vigilancia({ alertas, seleccionar }: {
  alertas: EscenarioVigilancia[]
  seleccionar: (alerta: EscenarioVigilancia) => void
}) {
  const criticos = alertas.filter((a) => a.nivel === 'critico').length
  if (!alertas.length) {
    return (
      <div className="rounded-superficie border border-dashed border-divisor p-8 text-center">
        <CloudRainIcon className="mx-auto size-7 text-gris" aria-hidden />
        <p className="mt-3 text-dato text-tinta-2">Sin escenarios en tu ámbito</p>
      </div>
    )
  }

  return (
    <div>
      <div className="mb-4 flex flex-wrap items-center gap-3 text-meta">
        <span className="text-gris">{alertas.length} {alertas.length === 1 ? 'escenario' : 'escenarios'}</span>
        {criticos > 0 ? <span className="rounded-full border border-critico/30 bg-critico/5 px-2.5 py-1 text-critico">{criticos} {criticos === 1 ? 'crítico' : 'críticos'}</span> : null}
      </div>
      <ul aria-label="Escenarios de vigilancia" className="grid gap-4 md:grid-cols-2 xl:grid-cols-3">
        {alertas.map((alerta) => {
          const Icono = alerta.tipo === 'clima' ? CloudRainIcon : RoadHorizonIcon
          const nivel = NIVELES[alerta.nivel]
          return (
            <li key={alerta.id} className="min-w-0">
              <button
                type="button"
                aria-label={`Ver escenario: ${alerta.titulo}`}
                aria-haspopup="dialog"
                onClick={() => seleccionar(alerta)}
                className="group relative flex h-full w-full cursor-pointer flex-col overflow-hidden rounded-superficie border border-divisor bg-superficie p-5 text-left transition-colors hover:border-divisor-alto hover:bg-superficie-alta active:bg-hover motion-reduce:transition-none"
              >
                <span className={`absolute inset-x-0 top-0 h-0.5 ${nivel.fondo}`} aria-hidden />
                <span className="flex w-full flex-wrap items-center justify-between gap-2">
                  <Semaforo nivel={alerta.nivel} />
                  <time dateTime={alerta.fecha} className="text-meta text-gris">{formatearFechaCorta(alerta.fecha)}</time>
                </span>
                <span className="mt-5 flex w-full items-center gap-3">
                  <Icono className={`size-7 shrink-0 ${nivel.texto}`} weight="duotone" aria-hidden />
                  <span className="text-cuerpo font-semibold text-tinta">{alerta.evento}</span>
                </span>
                <span className="mt-3 flex items-start gap-1.5 text-dato text-tinta-2">
                  <MapPinIcon className="mt-0.5 size-4 shrink-0" aria-hidden />
                  <span>{alerta.zona}</span>
                </span>
                {alerta.probabilidad !== undefined ? (
                  <span className="mt-5 flex w-full flex-wrap items-end justify-between gap-3 border-t border-divisor pt-4">
                    <span><span className="numero block text-titulo text-tinta">{formatearPorcentaje(alerta.probabilidad)}</span><span className="mt-1 block text-meta text-gris">Prob. de emergencia</span></span>
                    {alerta.clientes !== undefined ? <span className="text-meta text-gris">{formatearEntero(alerta.clientes)} clientes</span> : null}
                  </span>
                ) : null}
                <span className="mt-auto w-full pt-5">
                  {alerta.mesPico ? <span className="mb-3 block text-meta text-gris">Pico: {etiquetaMes(alerta.mesPico)}</span> : null}
                  <span className="flex items-center justify-between border-t border-divisor pt-3 text-meta font-medium text-tinta-2 group-hover:text-tinta">
                    Ver detalle <ArrowUpRightIcon size={17} aria-hidden />
                  </span>
                </span>
              </button>
            </li>
          )
        })}
      </ul>
    </div>
  )
}
