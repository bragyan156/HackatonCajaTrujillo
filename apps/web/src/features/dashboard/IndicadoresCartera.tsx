import { Cifra } from '@/components/Cifra'
import { GraficoArea } from '@/components/GraficoArea'
import { NIVELES, Semaforo } from '@/components/Semaforo'
import { obtenerCorteCartera } from '@/lib/mock/cortes-cartera'
import { formatearEntero, formatearPorcentaje } from '@/lib/formato'
import { useSesion } from '@/app/sesion'

const millones = (v: number) => `S/ ${(v / 1_000_000).toLocaleString('es-PE', { maximumFractionDigits: 1 })} M`

export function IndicadoresCartera({ corteId }: { corteId: string }) {
  const { escenario } = useSesion()
  const datos = obtenerCorteCartera(corteId, escenario.severidad)
  const alDia = datos.carteraTotal - datos.saldoConAtraso

  return (
    <section aria-label="Indicadores de cartera" className="mb-10 rounded-superficie border border-divisor bg-superficie">
      <div className="grid gap-x-8 gap-y-7 px-5 py-7 sm:grid-cols-2 sm:px-7 xl:grid-cols-4">
        <Cifra etiqueta="Saldo pendiente total" valor={millones(datos.carteraTotal)} />
        <Cifra etiqueta="Saldo con atraso" valor={millones(datos.saldoConAtraso)} acento />
        <Cifra etiqueta="Cartera al día" valor={formatearPorcentaje(alDia / datos.carteraTotal)} />
        <Cifra etiqueta="Saldo vulnerable o crítico" valor={millones(datos.saldoExpuesto)} />
      </div>

      <div className="grid border-t border-divisor xl:grid-cols-[1.5fr_1fr]">
        <div className="min-w-0 px-5 py-6 sm:px-7">
          <h3 className="mb-5 text-dato font-semibold">Evolución del saldo pendiente</h3>
          <GraficoArea key={corteId} serie={datos.evolucion} formatearValor={millones} altura={240} etiqueta={`Saldo pendiente hasta ${datos.etiqueta.toLowerCase()}`} />
        </div>
        <div className="min-w-0 border-t border-divisor px-5 py-6 sm:px-7 xl:border-t-0 xl:border-l">
          <h3 className="text-dato font-semibold">Créditos por nivel de riesgo</h3>
          <div className="my-6 flex h-2 gap-0.5 overflow-hidden rounded-full" aria-hidden>
            {datos.distribucion.map((d) => (
              <span key={d.nivel} className={NIVELES[d.nivel].fondo} style={{ width: `${d.clientes / datos.creditos * 100}%` }} />
            ))}
          </div>
          <ul className="space-y-4">
            {datos.distribucion.map((d) => (
              <li key={d.nivel} className="flex flex-wrap items-center justify-between gap-2">
                <Semaforo nivel={d.nivel} />
                <span className="cifra text-dato text-tinta">
                  {formatearEntero(d.clientes)} <span className="ml-2 text-meta text-gris">{formatearPorcentaje(d.clientes / datos.creditos, 1)}</span>
                </span>
              </li>
            ))}
          </ul>
        </div>
      </div>
    </section>
  )
}
