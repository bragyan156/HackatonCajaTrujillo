import { Link, useParams, useSearchParams } from 'react-router'
import { ArrowLeftIcon, ArrowUpRightIcon } from '@phosphor-icons/react'
import { lazy, Suspense } from 'react'
import { useCartera } from '@/app/operaciones-contexto'
import { EstadoGestion } from '@/components/EstadoGestion'
import { Encabezado, Seccion } from '@/components/Seccion'
import { Cifra } from '@/components/Cifra'
import { Semaforo } from '@/components/Semaforo'
import { Cargando } from '@/components/Estados'
import { ResumenEvidencia } from '@/features/evidence/components/ResumenEvidencia'
import { formatearPorcentaje, formatearSoles } from '@/lib/formato'
import type { ClienteCartera } from '@/lib/api/types'
import { SeccionesExpediente } from './SeccionesExpediente'

const DetalleGestion = lazy(async () => ({ default: (await import('./DetalleGestion')).DetalleGestion }))

/** Resumen inicial del expediente enlazado desde el panel del asesor. */
export function ExpedienteCliente() {
  const { clienteId } = useParams()
  const cliente = useCartera().find((c) => c.clienteId === clienteId)
  return (
    <div className="mx-auto max-w-4xl">
      <Link to="/cartera" className="mb-7 inline-flex min-h-11 items-center gap-2 rounded-control text-dato text-tinta-2 hover:text-white">
        <ArrowLeftIcon size={17} aria-hidden />Volver a la cartera
      </Link>
      {!cliente ? <Encabezado titulo="Expediente no encontrado" /> : (
        <>
          <Encabezado etiqueta={`Expediente · ${cliente.clienteId}`} titulo={cliente.negocio} acciones={<><Semaforo nivel={cliente.nivelRiesgo} /><EstadoGestion estado={cliente.estadoGestion} /></>} />
          <DetalleExpediente cliente={cliente} />
        </>
      )}
    </div>
  )
}

/** Comparte el expediente entre la ruta directa y el panel de la cartera. */
export function DetalleExpediente({ cliente, compacto = false }: { cliente: ClienteCartera; compacto?: boolean }) {
  const [params] = useSearchParams()
  const prefijo = `expediente-${cliente.clienteId}`
  const inicio = params.get('seccion') === 'evidencias' ? 'gestion' : params.get('tab')
  const situacion = cliente.diasAtraso > 0 ? 'En atraso' : 'Al día'
  const vencimiento = cliente.diasAlVencimiento < 0
    ? `Categoría SBS ${cliente.categoria ?? ''}`.trim()
    : cliente.diasAlVencimiento === 0
      ? 'Hoy'
      : `En ${cliente.diasAlVencimiento} ${cliente.diasAlVencimiento === 1 ? 'día' : 'días'}`

  return (
    <div>
      <div className="pb-6">
        {compacto ? (
          <dl className="grid grid-cols-3 gap-3 sm:gap-5">
            {[
              ['Deuda pendiente', formatearSoles(cliente.saldoCapital)],
              ['Cuota', formatearSoles(cliente.cuota)],
              ['Días de atraso', String(cliente.diasAtraso)],
            ].map(([etiqueta, valor]) => (
              <div key={etiqueta} className="min-w-0">
                <dt className="text-meta text-gris">{etiqueta}</dt>
                <dd className="cifra mt-2 break-words text-dato font-semibold text-white sm:text-subtitulo">{valor}</dd>
              </div>
            ))}
          </dl>
        ) : (
          <div className="grid gap-7 sm:grid-cols-3">
            <Cifra etiqueta="Deuda pendiente" valor={formatearSoles(cliente.saldoCapital)} />
            <Cifra etiqueta="Cuota" valor={formatearSoles(cliente.cuota)} />
            <Cifra etiqueta="Días de atraso" valor={cliente.diasAtraso} />
          </div>
        )}
      </div>
      <SeccionesExpediente prefijo={prefijo} inicio={inicio} solicitud={params.get('seccion')} enPanel={compacto}>
        <div id={`${prefijo}-negocio`} className="expediente-bloque">
          <Seccion titulo="Negocio y atención">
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
          </Seccion>
        </div>
        <div id={`${prefijo}-deuda`} className="expediente-bloque">
          <Seccion titulo="Estado de la deuda">
            <p className="mb-6 text-dato text-tinta-2">{cliente.diasAtraso > 0 ? 'Este crédito registra días de atraso.' : 'Este crédito no registra días de atraso.'}</p>
            <dl className="divide-y divide-divisor border-t border-divisor">
              {[
                ['Situación de pago', situacion],
                ['Próximo vencimiento', vencimiento],
                ['Días de atraso', String(cliente.diasAtraso)],
                ['Cuota programada', formatearSoles(cliente.cuota)],
                ['Capital pendiente', formatearSoles(cliente.saldoCapital)],
              ].map(([etiqueta, valor]) => (
                <div key={etiqueta} className="flex flex-wrap items-baseline justify-between gap-x-4 gap-y-1 py-4 text-dato">
                  <dt className="text-tinta-2">{etiqueta}</dt>
                  <dd className={`cifra font-medium ${etiqueta === 'Situación de pago' && cliente.diasAtraso > 0 ? 'text-vulnerable' : 'text-white'}`}>{valor}</dd>
                </div>
              ))}
            </dl>
            <p className="mt-5 text-meta text-gris">Esta muestra no incluye cronogramas ni movimientos de pago.</p>
          </Seccion>
          <ResumenEvidencia clientCode={cliente.clienteId} titulo="Evidencia confirmada" descripcion="Cifras extraídas de los documentos que confirmó el asesor." acciones={<Link to={`/cartera?cliente=${cliente.clienteId}&tab=gestion&seccion=evidencias`} className="inline-flex min-h-11 items-center gap-2 text-dato text-tinta-2 hover:text-white">Ver evidencias en Gestión<ArrowUpRightIcon size={16} aria-hidden /></Link>} />
        </div>
        <div id={`${prefijo}-riesgo`} className="expediente-bloque">
          <Seccion titulo={cliente.estadoClimatico ? 'Pronóstico del modelo' : 'Factores del escenario'}>
            <dl className="space-y-5">
              {(cliente.estadoClimatico ? [
                ['Rubro', cliente.rubro ?? ''],
                ['Estado climático del distrito', cliente.estadoClimatico],
                ['Probabilidad de emergencia por lluvias', formatearPorcentaje(cliente.caidaIngresosEstimada)],
                ['Categoría SBS actual → esperada', `${cliente.categoria} → ${cliente.categoriaEsperada}`],
                ['Probabilidad de deterioro (3 meses)', formatearPorcentaje(cliente.probAtraso30)],
                ['Gasto esperado en provisiones', formatearSoles(cliente.perdidaProxy)],
              ] : [
                ['Exposición directa', cliente.exposicionDirecta ? 'Sí' : 'No'],
                ['Exposición logística', cliente.exposicionLogistica ? 'Sí' : 'No'],
                ['Caída de ingresos estimada', formatearPorcentaje(cliente.caidaIngresosEstimada)],
                ['Probabilidad ilustrativa de atraso', formatearPorcentaje(cliente.probAtraso30)],
                ['Pérdida potencial proxy', formatearSoles(cliente.perdidaProxy)],
              ]).map(([etiqueta, valor]) => (
                <div key={etiqueta} className="flex flex-wrap justify-between gap-x-4 gap-y-2 border-b border-divisor pb-4 text-dato">
                  <dt className="text-tinta-2">{etiqueta}</dt><dd className="cifra text-white">{valor}</dd>
                </div>
              ))}
            </dl>
          </Seccion>
        </div>
        <div id={`${prefijo}-gestion`} className="expediente-bloque expediente-bloque--final">
          <Seccion titulo="Gestión del cliente">
            <Suspense fallback={<Cargando etiqueta="Cargando gestión" />}>
              <DetalleGestion cliente={cliente} />
            </Suspense>
          </Seccion>
        </div>
      </SeccionesExpediente>
    </div>
  )
}
