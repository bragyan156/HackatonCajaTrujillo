import { casoDe } from '@/lib/gestion'
import { Link, useParams } from 'react-router'
import { ArrowLeftIcon, ArrowUpRightIcon } from '@phosphor-icons/react'
import { useState } from 'react'
import { useCartera, useOperaciones } from '@/app/operaciones-contexto'
import { Pestanas } from '@/components/Pestanas'
import { EstadoGestion } from '@/components/EstadoGestion'
import { Encabezado, Seccion } from '@/components/Seccion'
import { Cifra } from '@/components/Cifra'
import { Semaforo } from '@/components/Semaforo'
import { ResumenEvidencia } from '@/features/evidence/components/ResumenEvidencia'
import { formatearPorcentaje, formatearSoles } from '@/lib/formato'

/** Resumen inicial del expediente enlazado desde el panel del asesor. */
export function ExpedienteCliente() {
  const { clienteId } = useParams()
  const cliente = useCartera().find((c) => c.clienteId === clienteId)
  const { casos } = useOperaciones()
  const [tab, setTab] = useState('negocio')
  const ingresos = cliente ? Math.round(cliente.cuota * 5.8) : 0
  const gastos = Math.round(ingresos * 0.58)
  const obligaciones = cliente ? Math.round(cliente.cuota * 1.25) : 0
  const ajustado = cliente ? Math.round(ingresos * (1 - cliente.caidaIngresosEstimada)) : 0

  return (
    <div className="mx-auto max-w-4xl">
      <Link to="/dashboard" className="mb-7 inline-flex min-h-11 items-center gap-2 rounded-control text-dato text-tinta-2 hover:text-white">
        <ArrowLeftIcon size={17} aria-hidden />Volver al estado de cartera
      </Link>
      {!cliente ? <Encabezado titulo="Expediente no encontrado" /> : (
        <>
          <Encabezado etiqueta={`Expediente · ${cliente.clienteId}`} titulo={cliente.negocio} acciones={<Link to={`/gestiones?cliente=${cliente.clienteId}`} className="inline-flex min-h-11 items-center rounded-control bg-rojo-hondo px-4 text-dato text-white">Abrir gestión</Link>} />
          <div className="mb-8 flex items-center gap-4"><Semaforo nivel={cliente.nivelRiesgo} /><EstadoGestion estado={cliente.estadoGestion} /></div>
          <Seccion titulo="Crédito">
            <div className="grid gap-7 sm:grid-cols-3">
              <Cifra etiqueta="Deuda pendiente" valor={formatearSoles(cliente.saldoCapital)} />
              <Cifra etiqueta="Cuota" valor={formatearSoles(cliente.cuota)} />
              <Cifra etiqueta="Días de atraso" valor={cliente.diasAtraso} />
            </div>
          </Seccion>
          <Pestanas etiqueta="Secciones del expediente" items={[{ id: 'negocio', titulo: 'Negocio' }, { id: 'economia', titulo: 'Economía' }, { id: 'riesgo', titulo: 'Riesgo' }, { id: 'historial', titulo: 'Historial' }]} valor={tab} cambiar={setTab}>
          {tab === 'negocio' ? <Seccion titulo="Negocio y atención">
            <dl className="grid gap-x-10 gap-y-6 text-dato sm:grid-cols-2">
              {[
                ['Lugar', `${cliente.distrito}, ${cliente.provincia}`],
                ['Asesor', cliente.asesor],
                ['Agencia', cliente.agencia],
                ['Riesgo de atraso a 30 días', formatearPorcentaje(cliente.probAtraso30)],
              ].map(([etiqueta, valor]) => (
                <div key={etiqueta}><dt className="text-meta text-gris">{etiqueta}</dt><dd className="mt-2 text-white">{valor}</dd></div>
              ))}
            </dl>
          </Seccion> : tab === 'economia' ? <>
          <Seccion titulo="Capacidad de pago estimada" descripcion="Cifras ilustrativas calculadas con datos de demostración; no provienen de documentos del cliente.">
            <div className="grid gap-7 sm:grid-cols-2"><Cifra etiqueta="Ingresos mensuales estimados" valor={formatearSoles(ingresos)} /><Cifra etiqueta="Ingresos ajustados al escenario" valor={formatearSoles(ajustado)} /><Cifra etiqueta="Gastos estimados" valor={formatearSoles(gastos)} /><Cifra etiqueta="Obligaciones mensuales estimadas" valor={formatearSoles(obligaciones)} /><Cifra etiqueta="Excedente normal estimado" valor={formatearSoles(ingresos - gastos - obligaciones)} /><Cifra etiqueta="Excedente ajustado" valor={formatearSoles(ajustado - gastos - obligaciones)} acento={ajustado - gastos - obligaciones < 0} /></div>
          </Seccion>
          <ResumenEvidencia clientCode={cliente.clienteId} titulo="Evidencia confirmada" descripcion="Cifras reales leídas de los documentos del cliente que el asesor confirmó." acciones={<Link to={`/gestiones?cliente=${cliente.clienteId}&tab=evidencias`} className="inline-flex items-center gap-2 text-dato text-tinta-2 hover:text-white">Ver evidencias en Gestiones<ArrowUpRightIcon size={16} aria-hidden /></Link>} />
          </> : tab === 'riesgo' ? <Seccion titulo="Factores del escenario">
            <dl className="space-y-5">{[
              ['Exposición directa', cliente.exposicionDirecta ? 'Sí' : 'No'],
              ['Exposición logística', cliente.exposicionLogistica ? 'Sí' : 'No'],
              ['Caída de ingresos estimada', formatearPorcentaje(cliente.caidaIngresosEstimada)],
              ['Probabilidad ilustrativa de atraso', formatearPorcentaje(cliente.probAtraso30)],
              ['Pérdida potencial proxy', formatearSoles(cliente.perdidaProxy)],
            ].map(([etiqueta, valor]) => <div key={etiqueta} className="flex justify-between gap-4 border-b border-divisor pb-4 text-dato"><dt className="text-tinta-2">{etiqueta}</dt><dd className="cifra text-white">{valor}</dd></div>)}</dl>
          </Seccion> : <Seccion titulo="Historial de atención">
            <ol className="space-y-5">{[...casoDe(casos, cliente.clienteId).historial].reverse().map((ev) => <li key={ev.id} className="border-l border-divisor pl-4"><p className="text-dato font-medium text-white">{ev.accion}</p><p className="mt-1 text-dato text-tinta-2">{ev.detalle}</p><p className="mt-2 text-meta text-gris">{ev.responsable} · {new Date(ev.fecha).toLocaleString('es-PE')}</p></li>)}</ol>
            {casoDe(casos, cliente.clienteId).historial.length === 0 ? <p className="text-dato text-gris">Sin actividad registrada.</p> : null}
          </Seccion>}
          </Pestanas>
        </>
      )}
    </div>
  )
}
