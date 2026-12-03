import { NIVELES, Semaforo } from '@/components/Semaforo'
import { formatearEntero, formatearPorcentaje, formatearSoles } from '@/lib/formato'
import type { AgenciaResumen } from '@/lib/mock/zona'

/** Comparacion de agencias. Ordenada por saldo expuesto. */
export function TablaAgencias({ agencias }: { agencias: AgenciaResumen[] }) {
  const maximo = Math.max(...agencias.map((a) => a.saldoExpuesto))

  return (
    <div className="overflow-x-auto">
      <table className="w-full min-w-[720px] border-collapse text-dato">
        <thead>
          <tr className="border-b border-divisor-alto">
            {['Agencia', 'Riesgo', 'Saldo expuesto', 'Críticos', 'Cobertura', 'Pérdida potencial'].map(
              (h, i) => (
                <th
                  key={h}
                  className={`etiqueta pb-3 text-gris ${i === 0 ? 'text-left' : 'text-right'}`}
                >
                  {h}
                </th>
              ),
            )}
          </tr>
        </thead>
        <tbody>
          {agencias.map((a) => {
            const cobertura = a.capacidadSemanal / a.clientesPrioritarios
            return (
              <tr key={a.agenciaId} className="border-b border-divisor transition-colors hover:bg-hover">
                <td className="py-4 pr-4">
                  <p className="font-medium text-tinta">{a.nombre}</p>
                  <p className="text-meta text-gris">
                    {a.provincia} · {a.asesores} asesores
                  </p>
                </td>

                <td className="py-4 pl-4 text-right">
                  <div className="flex justify-end">
                    <Semaforo nivel={a.nivelRiesgo} />
                  </div>
                </td>

                <td className="py-4 pl-4 text-right">
                  <p className="cifra text-tinta">{formatearSoles(a.saldoExpuesto)}</p>
                  <div className="mt-1.5 flex justify-end">
                    <span className="block h-[3px] w-24 bg-divisor">
                      <span
                        className={`block h-full ${NIVELES[a.nivelRiesgo].fondo}`}
                        style={{ width: `${(a.saldoExpuesto / maximo) * 100}%` }}
                      />
                    </span>
                  </div>
                </td>

                <td className="cifra py-4 pl-4 text-right text-tinta">
                  {formatearEntero(a.clientesCriticos)}
                </td>

                <td className="py-4 pl-4 text-right">
                  <p className={`cifra ${cobertura < 0.25 ? 'text-critico' : 'text-tinta'}`}>
                    {formatearPorcentaje(cobertura)}
                  </p>
                  <p className="text-meta text-gris">
                    {a.capacidadSemanal} de {formatearEntero(a.clientesPrioritarios)}
                  </p>
                </td>

                <td className="cifra py-4 pl-4 text-right text-tinta">
                  {formatearSoles(a.perdidaProxy)}
                </td>
              </tr>
            )
          })}
        </tbody>
      </table>
    </div>
  )
}
