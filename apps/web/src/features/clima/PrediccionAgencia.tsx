import { useId } from 'react'
import { Link } from 'react-router'
import { ArrowRightIcon as ArrowRight, BuildingOfficeIcon as Building2 } from '@phosphor-icons/react'
import type { AgenciaResumen } from '@/lib/mock/zona'
import type { Peligro, Prediccion } from '@/lib/mock/prediccion'
import { PELIGROS } from '@/lib/mock/prediccion'
import { formatearEntero, formatearPorcentaje, formatearSoles } from '@/lib/formato'

const CONFIANZA = {
  alta: { texto: 'Confianza alta', clase: 'text-bajo' },
  media: { texto: 'Confianza media', clase: 'text-expuesto' },
  baja: { texto: 'Confianza baja', clase: 'text-vulnerable' },
}

export function DetallePrediccion({
  agencia,
  prediccion,
  horizonte,
  peligro,
}: {
  agencia: AgenciaResumen
  prediccion: Prediccion
  horizonte: number
  peligro: Peligro
}) {
  const conf = CONFIANZA[prediccion.confianza]
  const nombrePeligro = PELIGROS.find((p) => p.id === peligro)?.etiqueta

  return (
    <div aria-live="polite" aria-label={`Predicción de ${agencia.nombre}`}>
      <div className="mt-4 flex items-start gap-3">
        <span className="flex size-10 shrink-0 items-center justify-center rounded-control bg-hover text-tinta-2">
          <Building2 size={23} weight="duotone" aria-hidden />
        </span>
        <div>
          <h3 className="text-subtitulo">{agencia.nombre}</h3>
          <p className="mt-1 text-meta text-gris">{agencia.provincia} · Responsable: {agencia.jefe}</p>
        </div>
      </div>

      <p className="mt-4 text-meta text-gris">Probabilidad de afectación</p>
      <p className="numero text-display text-white">{formatearPorcentaje(prediccion.probabilidad)}</p>
      <p className="text-meta text-tinta-2">{nombrePeligro} · próximos {horizonte} {horizonte === 1 ? 'mes' : 'meses'}</p>

      <dl className="mt-4 grid grid-cols-2 gap-x-4 gap-y-3 border-t border-divisor pt-4">
        <div><dt className="text-meta text-gris">Mes pico</dt><dd className="mt-0.5 text-dato text-tinta">{prediccion.ventana}</dd></div>
        <div><dt className="text-meta text-gris">Calidad del dato</dt><dd className={`mt-0.5 text-dato ${conf.clase}`}>{conf.texto}</dd></div>
        <div><dt className="text-meta text-gris">Clientes expuestos</dt><dd className="cifra mt-0.5 text-dato text-tinta">{formatearEntero(prediccion.clientes)}</dd></div>
        <div><dt className="text-meta text-gris">Saldo expuesto</dt><dd className="cifra mt-0.5 text-dato text-tinta">{formatearSoles(prediccion.saldo)}</dd></div>
      </dl>

      <div className="mt-4 grid gap-2 border-t border-divisor pt-4">
        <Link
          to={`/cartera?agencia=${encodeURIComponent(agencia.nombre)}`}
          className="inline-flex min-h-11 items-center justify-between gap-2 rounded-control border border-divisor-alto px-4 text-dato text-white hover:bg-hover"
        >
          Ver cartera de la agencia<ArrowRight size={15} aria-hidden />
        </Link>
      </div>

      {prediccion.serie.length > 1 ? <MiniEvolucion serie={prediccion.serie} horizonte={horizonte} /> : null}

      {prediccion.senales.length > 0 ? (
      <details className="mt-4 border-t border-divisor pt-3">
        <summary className="cursor-pointer text-meta text-gris transition-colors hover:text-tinta">Señales consideradas</summary>
        <ul className="mt-2 space-y-1.5">
          {prediccion.senales.map((senal) => (
            <li key={senal} className="text-meta leading-relaxed text-tinta-2">· {senal}</li>
          ))}
        </ul>
      </details>
      ) : null}
    </div>
  )
}

function MiniEvolucion({ serie, horizonte }: { serie: { dia: number; valor: number }[]; horizonte: number }) {
  const id = useId()
  const ancho = 280
  const alto = 56
  const margen = 4
  const max = Math.max(0.1, ...serie.map((p) => p.valor))
  const px = (i: number) => margen + (i / (serie.length - 1)) * (ancho - margen * 2)
  const py = (valor: number) => alto - margen - (valor / max) * (alto - margen * 2)
  const linea = serie.map((p, i) => `${i === 0 ? 'M' : 'L'}${px(i).toFixed(1)},${py(p.valor).toFixed(1)}`).join(' ')
  const area = `${linea} L${px(serie.length - 1).toFixed(1)},${alto - margen} L${margen},${alto - margen} Z`
  const pico = serie.reduce((a, b) => (b.valor > a.valor ? b : a))
  const indice = serie.indexOf(pico)

  return (
    <div className="mt-4">
      <p className="mb-2 text-meta text-gris">Evolución mensual prevista</p>
      <svg viewBox={`0 0 ${ancho} ${alto}`} className="w-full" role="img" aria-label={`Evolución mensual de la probabilidad prevista a ${horizonte} meses`}>
        <defs>
          <linearGradient id={`evolucion-${id}`} x1="0" y1="0" x2="0" y2="1">
            <stop offset="0%" stopColor="var(--color-critico)" stopOpacity="0.4" />
            <stop offset="100%" stopColor="var(--color-critico)" stopOpacity="0" />
          </linearGradient>
        </defs>
        <path d={area} fill={`url(#evolucion-${id})`} />
        <path d={linea} fill="none" stroke="var(--color-critico)" strokeWidth="1.5" />
        <circle cx={px(indice)} cy={py(pico.valor)} r="2.6" fill="var(--color-critico)" />
      </svg>
      <div className="mt-1 flex justify-between text-meta text-gris">
        <span>Mes 1</span>
        <span>Pico: mes {pico.dia}</span>
        <span>Mes {horizonte}</span>
      </div>
    </div>
  )
}
