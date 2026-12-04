import { useState } from 'react'
import { CloudWarningIcon } from '@phosphor-icons/react'
import { Boton } from '@/components/Boton'
import { Cifra } from '@/components/Cifra'
import { Cargando, Vacio } from '@/components/Estados'
import { Seccion } from '@/components/Seccion'
import { Selector } from '@/components/Selector'
import { formatearEntero, formatearPorcentaje, formatearSoles } from '@/lib/formato'
import { useProvisionSummary, useProvisionZones } from '../hooks/use-credit-risk'
import type { ProvisionZone } from '../types'

const MESES = ['ene', 'feb', 'mar', 'abr', 'may', 'jun', 'jul', 'ago', 'sep', 'oct', 'nov', 'dic']
const ZONAS_VISIBLES = 10

const ESTADOS: Record<string, { etiqueta: string; color: string }> = {
  critico: { etiqueta: 'Crítico', color: 'text-critico' },
  alto: { etiqueta: 'Alto', color: 'text-vulnerable' },
  medio: { etiqueta: 'Medio', color: 'text-expuesto' },
  bajo: { etiqueta: 'Bajo', color: 'text-bajo' },
  sin_dato: { etiqueta: 'Sin dato', color: 'text-gris' },
}

/** `2026-03` -> `mar 2026`. */
function mes(periodo: string) {
  const [anio, numero] = periodo.split('-')
  return `${MESES[Number(numero) - 1] ?? numero} ${anio}`
}

function capitalizar(texto: string) {
  return texto.charAt(0).toUpperCase() + texto.slice(1)
}

function zonasConImpacto(zonas: ProvisionZone[]) {
  return zonas
    .filter((z) => z.gasto_provisiones_esperado > 0)
    .sort((a, b) => b.gasto_provisiones_esperado - a.gasto_provisiones_esperado)
    .slice(0, ZONAS_VISIBLES)
}

/** Expected provision expense from the climate forecast (`/credit-risk`), for the zone manager. */
export function PronosticoProvisiones() {
  const [meses, setMeses] = useState(3)
  const resumen = useProvisionSummary(meses)
  const zonas = useProvisionZones(meses)
  const maximo = resumen.data?.max_months ?? 6
  const opciones = Array.from({ length: maximo }, (_, i) => ({
    valor: String(i + 1),
    etiqueta: i === 0 ? 'Próximo mes' : `Próximos ${i + 1} meses`,
  }))

  const selector = (
    <div className="w-full sm:w-56">
      <Selector etiqueta="Ventana del pronóstico" valor={String(meses)} opciones={opciones} cambiar={(v) => setMeses(Number(v))} />
    </div>
  )

  let contenido
  if (resumen.isError || zonas.isError) {
    contenido = (
      <Vacio
        icono={CloudWarningIcon}
        titulo="No pudimos cargar el pronóstico de provisiones"
        descripcion="La API no devolvió el pronóstico. Revisa que el worker lo haya generado y vuelve a intentar."
        accion={<Boton onClick={() => { void resumen.refetch(); void zonas.refetch() }}>Reintentar</Boton>}
      />
    )
  } else if (!resumen.data || !zonas.data) {
    contenido = <Cargando etiqueta="Cargando pronóstico de provisiones" />
  } else {
    const t = resumen.data.totals
    const filas = zonasConImpacto(zonas.data)
    contenido = (
      <>
        <p className="mb-6 text-meta text-gris">
          {capitalizar(`${mes(t.periodo_desde)} – ${mes(t.periodo_hasta)} · datos hasta ${mes(resumen.data.data_until)}`)}
        </p>
        <div className="mb-8 grid gap-8 rounded-superficie border border-divisor bg-superficie p-6 sm:grid-cols-2 xl:grid-cols-4">
          <Cifra etiqueta="Gasto esperado en provisiones" valor={formatearSoles(t.gasto_provisiones_esperado)} acento />
          <Cifra etiqueta="Provisión requerida esperada" valor={formatearSoles(t.provision_requerida_esperada)} nota={`Hoy: ${formatearSoles(t.provision_constituida)}`} />
          <Cifra etiqueta="Clientes afectados" valor={formatearEntero(t.clientes_afectados)} nota={`De ${formatearEntero(t.clientes)} clientes`} />
          <Cifra etiqueta="Saldo de capital evaluado" valor={formatearSoles(t.saldo_capital)} nota={`${formatearEntero(t.creditos)} créditos`} />
        </div>
        {filas.length === 0 ? (
          <p className="text-dato text-gris">Ninguna zona con clientes tiene gasto esperado en esta ventana.</p>
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full min-w-[720px] text-left text-dato">
              <caption className="sr-only">Zonas con mayor gasto esperado en provisiones</caption>
              <thead className="border-b border-divisor text-meta text-gris">
                <tr>{['Distrito', 'Estado climático', 'Prob. máxima', 'Mes pico', 'Clientes afectados', 'Gasto esperado'].map((h) => <th key={h} className="px-4 py-4 font-medium">{h}</th>)}</tr>
              </thead>
              <tbody>
                {filas.map((z) => {
                  const estado = ESTADOS[z.estado] ?? { etiqueta: z.estado, color: 'text-tinta-2' }
                  return (
                    <tr key={z.ubigeo} className="border-b border-divisor">
                      <td className="px-4 py-5"><p className="text-white">{z.distrito}</p><p className="mt-1 text-meta text-gris">{z.provincia}, {z.departamento}</p></td>
                      <td className={`px-4 py-5 font-medium ${estado.color}`}>{estado.etiqueta}</td>
                      <td className="cifra px-4 py-5">{formatearPorcentaje(z.prob_max)}</td>
                      <td className="px-4 py-5">{mes(z.mes_pico)}</td>
                      <td className="cifra px-4 py-5">{formatearEntero(z.clientes_afectados)}</td>
                      <td className="cifra px-4 py-5 text-white">{formatearSoles(z.gasto_provisiones_esperado)}</td>
                    </tr>
                  )
                })}
              </tbody>
            </table>
          </div>
        )}
      </>
    )
  }

  return (
    <Seccion
      titulo="Pronóstico de provisiones por clima"
      descripcion="Modelo de riesgo entrenado con clima histórico público (SENAMHI, ENFEN, CENEPRED, INDECI) sobre una cartera sintética de demostración. Se actualiza cuando el worker vuelve a generar el pronóstico."
      acciones={selector}
    >
      {contenido}
    </Seccion>
  )
}
