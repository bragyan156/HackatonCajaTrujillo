import { useId, useState } from 'react'

export interface PuntoSerie {
  x: string
  y: number
  nota?: string
}

interface Props {
  serie: PuntoSerie[]
  /** Valor maximo del eje. Si se omite se toma del mayor de la serie. */
  maximo?: number
  formatearValor: (v: number) => string
  altura?: number
  etiqueta?: string
}

const PAD = { arriba: 16, derecha: 8, abajo: 28, izquierda: 56 }

/** Grafico de area con degradado. Referencia: dashboard-tabla.jpg. */
export function GraficoArea({ serie, maximo, formatearValor, altura = 260, etiqueta = 'Evolución de la serie' }: Props) {
  const id = useId()
  const [activo, setActivo] = useState<number | null>(null)

  const ancho = 720
  const max = maximo ?? Math.max(1, ...serie.map((p) => p.y)) * 1.1
  const interior = {
    ancho: ancho - PAD.izquierda - PAD.derecha,
    alto: altura - PAD.arriba - PAD.abajo,
  }

  const px = (i: number) =>
    PAD.izquierda + (serie.length === 1 ? 0 : (i / (serie.length - 1)) * interior.ancho)
  const py = (v: number) => PAD.arriba + interior.alto - (v / max) * interior.alto

  const linea = serie.map((p, i) => `${i === 0 ? 'M' : 'L'}${px(i)},${py(p.y)}`).join(' ')
  const area = `${linea} L${px(serie.length - 1)},${PAD.arriba + interior.alto} L${px(0)},${
    PAD.arriba + interior.alto
  } Z`

  const marcas = [0, 0.25, 0.5, 0.75, 1].map((f) => max * f)
  const p = activo === null ? null : serie[activo]

  return (
    <div className="relative">
      <svg
        viewBox={`0 0 ${ancho} ${altura}`}
        className="w-full"
        role="img"
        aria-label={etiqueta}
        onMouseLeave={() => setActivo(null)}
      >
        <defs>
          <linearGradient id={`g-${id}`} x1="0" y1="0" x2="0" y2="1">
            <stop offset="0%" stopColor="var(--color-rojo)" stopOpacity="0.38" />
            <stop offset="100%" stopColor="var(--color-rojo)" stopOpacity="0" />
          </linearGradient>
        </defs>

        {marcas.map((v) => (
          <g key={v}>
            <line
              x1={PAD.izquierda}
              x2={ancho - PAD.derecha}
              y1={py(v)}
              y2={py(v)}
              stroke="var(--color-divisor)"
              strokeWidth="1"
            />
            <text
              x={PAD.izquierda - 12}
              y={py(v) + 4}
              textAnchor="end"
              className="fill-gris font-interfaz text-[11px]"
            >
              {formatearValor(v)}
            </text>
          </g>
        ))}

        <path d={area} fill={`url(#g-${id})`} />
        <path d={linea} fill="none" stroke="var(--color-rojo)" strokeWidth="2" />

        {serie.map((punto, i) => (
          <g key={punto.x}>
            <rect
              x={px(i) - interior.ancho / (serie.length * 2)}
              y={PAD.arriba}
              width={interior.ancho / serie.length}
              height={interior.alto}
              fill="transparent"
              onMouseEnter={() => setActivo(i)}
              onTouchStart={() => setActivo(i)}
            />
            <circle
              cx={px(i)}
              cy={py(punto.y)}
              r={3}
              fill={activo === i ? 'var(--color-rojo)' : 'var(--color-fondo)'}
              stroke="var(--color-rojo)"
              strokeWidth="1.5"
            />
            <text
              x={px(i)}
              y={altura - 8}
              textAnchor="middle"
              className="fill-gris font-interfaz text-[11px]"
            >
              {punto.x}
            </text>
          </g>
        ))}

        {activo !== null ? (
          <line
            x1={px(activo)}
            x2={px(activo)}
            y1={py(serie[activo]!.y)}
            y2={PAD.arriba + interior.alto}
            stroke="var(--color-rojo)"
            strokeWidth="1"
            strokeDasharray="3 3"
          />
        ) : null}
      </svg>

      {p ? (
        <div
          className="pointer-events-none absolute -translate-x-1/2 -translate-y-full border border-divisor-alto bg-superficie-alta px-3.5 py-2.5"
          style={{
            left: `${(px(activo!) / ancho) * 100}%`,
            top: `${(py(p.y) / altura) * 100 - 4}%`,
          }}
        >
          <p className="etiqueta text-gris">{p.x}</p>
          <p className="cifra mt-1 text-dato font-medium text-tinta">{formatearValor(p.y)}</p>
          {p.nota ? <p className="mt-0.5 text-meta text-gris">{p.nota}</p> : null}
        </div>
      ) : null}
    </div>
  )
}
