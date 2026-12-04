import { useEffect, useMemo, useRef, useState, type ReactNode } from 'react'
import { Link } from 'react-router'
import { ArrowRightIcon as ArrowRight, BuildingOfficeIcon as Building2, MapPinIcon as MapPin, UsersThreeIcon as Users, WalletIcon as Wallet } from '@phosphor-icons/react'
import { Seccion } from '@/components/Seccion'
import { Semaforo } from '@/components/Semaforo'
import { Selector } from '@/components/Selector'
import { useSesion } from '@/app/sesion'
import { obtenerIndicadores } from '@/lib/mock/indicadores'
import { AGENCIAS, type AgenciaResumen } from '@/lib/mock/zona'
import { formatearEntero, formatearPorcentaje, formatearSoles } from '@/lib/formato'

/** Fixture HTML de Folium. El backend podrá servir otro HTML con el mismo contrato
 * postMessage: cauce:agencia { id } y cauce:seleccionar { id }.
 */
export function MapaAgencias({
  ambito,
  valores,
  detalle,
  alSeleccionar,
}: {
  ambito?: string
  /** Probabilidad por agencia, de 0 a 1. Activa la capa de predicción. */
  valores?: Record<string, number>
  detalle?: (agencia: AgenciaResumen) => ReactNode
  /** Notifies the agency picked on the map or in the selector. */
  alSeleccionar?: (agencia: AgenciaResumen) => void
}) {
  const calor = Boolean(valores)
  const agencias = useMemo(() => AGENCIAS.filter((a) => !ambito || a.nombre === ambito), [ambito])
  const valoresVisibles = useMemo(
    () => (valores ? Object.fromEntries(agencias.map((a) => [a.agenciaId, valores[a.agenciaId] ?? 0])) : undefined),
    [agencias, valores],
  )
  const frame = useRef<HTMLIFrameElement>(null)
  const listo = useRef(false)
  const seleccionPendiente = useRef<string | null>(null)
  const [seleccionada, setSeleccionada] = useState(agencias[0] ?? AGENCIAS[0]!)

  useEffect(() => {
    alSeleccionar?.(seleccionada)
  }, [alSeleccionar, seleccionada])

  useEffect(() => {
    function recibir(event: MessageEvent) {
      if (event.origin !== window.location.origin || event.source !== frame.current?.contentWindow) return
      if (event.data?.type === 'cauce:mapa-listo') {
        listo.current = true
        const ubicadas = agencias.filter((a) => a.latitud != null && a.longitud != null)
        if (ubicadas.length) {
          frame.current?.contentWindow?.postMessage(
            { type: 'cauce:agencias', agencias: ubicadas.map((a) => ({ id: a.agenciaId, nombre: a.nombre, lat: a.latitud, lon: a.longitud, nivel: a.nivelRiesgo })) },
            window.location.origin,
          )
        }
        if (valoresVisibles) frame.current?.contentWindow?.postMessage({ type: 'cauce:calor', valores: valoresVisibles }, window.location.origin)
        if (seleccionPendiente.current) {
          frame.current?.contentWindow?.postMessage({ type: 'cauce:seleccionar', id: seleccionPendiente.current }, window.location.origin)
          seleccionPendiente.current = null
        }
        return
      }
      if (event.data?.type !== 'cauce:agencia' || typeof event.data.id !== 'string') return
      const agencia = agencias.find((a) => a.agenciaId === event.data.id)
      if (agencia) setSeleccionada(agencia)
    }
    window.addEventListener('message', recibir)
    return () => window.removeEventListener('message', recibir)
  }, [agencias, valoresVisibles])

  useEffect(() => {
    if (!listo.current || !valoresVisibles) return
    frame.current?.contentWindow?.postMessage({ type: 'cauce:calor', valores: valoresVisibles }, window.location.origin)
  }, [valoresVisibles])

  function seleccionar(id: string) {
    const agencia = agencias.find((a) => a.agenciaId === id)
    if (!agencia) return
    setSeleccionada(agencia)
    if (listo.current) frame.current?.contentWindow?.postMessage({ type: 'cauce:seleccionar', id }, window.location.origin)
    else seleccionPendiente.current = id
  }

  return (
    <Seccion
      titulo={calor ? 'Predicción territorial' : 'Agencias en el territorio'}
      descripcion={calor ? 'Probabilidad prevista de afectación por agencia. El degradado se recorta a La Libertad y Lambayeque y no representa un pronóstico oficial ni áreas afectadas.' : undefined}
      acciones={!calor ? (
        <Link to="/clima#mapa-calor" className="inline-flex items-center gap-1.5 text-dato text-tinta-2 hover:text-white">
          Abrir monitor<ArrowRight size={15} aria-hidden />
        </Link>
      ) : undefined}
    >
      <div className="overflow-hidden rounded-superficie border border-divisor bg-superficie">
        <div className="grid lg:h-[min(600px,calc(100svh-10rem))] lg:grid-cols-[minmax(0,1.6fr)_minmax(280px,1fr)] lg:overflow-hidden">
          <div className="relative min-w-0">
            <iframe
              ref={frame}
              src="/mock/agencias.html"
              title={calor ? 'Mapa de predicción de riesgo por agencia' : 'Mapa de agencias de la zona norte'}
              className="block h-[360px] w-full border-0 sm:h-[430px] lg:h-full"
              loading="lazy"
            />
            <span className="pointer-events-none absolute top-4 left-14 max-w-[calc(100%-4.5rem)] rounded-control border border-divisor-alto bg-superficie-alta/95 px-3 py-2 text-meta text-tinta">
              <MapPin className="mr-1.5 inline size-3.5 text-tinta-2" aria-hidden />{ambito ?? 'Zona Norte'} · {agencias.length} {agencias.length === 1 ? 'agencia' : 'agencias'}
            </span>
            {calor ? (
              <div aria-label="Escala de probabilidad prevista" className="pointer-events-none absolute bottom-4 left-4 rounded-control border border-white/70 bg-white/95 px-3 py-2">
                <p className="text-[11px] font-medium text-[#242424]">Probabilidad prevista</p>
                <div
                  className="mt-1.5 h-1.5 w-36 rounded-full"
                  style={{ background: 'linear-gradient(90deg, #fff8e0 0%, #f5c400 35%, #ff8a1f 55%, #e5382a 75%, #961008 100%)' }}
                />
                <div className="mt-1 flex justify-between text-[10px] text-[#5c5c5c]">
                  <span>0 %</span><span>25</span><span>50</span><span>75</span><span>100 %</span>
                </div>
              </div>
            ) : null}
          </div>
          <div className="border-t border-divisor p-5 lg:h-full lg:min-h-0 lg:overflow-y-auto lg:overscroll-contain lg:border-t-0 lg:border-l sm:p-6">
            <Selector etiqueta="Consultar agencia" valor={seleccionada.agenciaId} cambiar={seleccionar} opciones={agencias.map((a) => ({ valor: a.agenciaId, etiqueta: a.nombre }))} />
            {detalle ? detalle(seleccionada) : <DetalleAgencia agencia={seleccionada} />}
          </div>
        </div>
      </div>
    </Seccion>
  )
}

function DetalleAgencia({ agencia: a }: { agencia: AgenciaResumen }) {
  const { escenario } = useSesion()
  const datos = obtenerIndicadores(a.agenciaId, escenario.severidad)
  const prioritarios = datos.distribucion.filter((d) => ['critico', 'vulnerable'].includes(d.nivel)).reduce((s, d) => s + d.clientes, 0)
  const criticos = datos.distribucion.find((d) => d.nivel === 'critico')!.clientes
  const cobertura = prioritarios ? Math.min(1, a.capacidadSemanal / prioritarios) : 1
  return (
    <div aria-live="polite" aria-label="Información de agencia">
      <div className="mt-6 flex items-start gap-3">
        <span className="flex size-10 shrink-0 items-center justify-center rounded-control bg-hover text-tinta-2"><Building2 size={23} weight="duotone" aria-hidden /></span>
        <div>
          <h3 className="text-subtitulo">{a.nombre}</h3>
          <p className="mt-1 text-meta text-gris">{a.provincia} · Responsable: {a.jefe}</p>
        </div>
      </div>
      <div className="mt-4"><Semaforo nivel={a.nivelRiesgo} /></div>
      <dl className="mt-5 space-y-4">
        <div><dt className="flex items-center gap-2 text-meta text-gris"><Wallet size={14} aria-hidden />Saldo vulnerable o crítico</dt><dd className="numero mt-1 text-seccion">{formatearSoles(datos.saldoExpuesto)}</dd></div>
        <div className="flex justify-between gap-4 border-t border-divisor pt-4">
          <div><dt className="text-meta text-gris">Clientes críticos</dt><dd className="mt-1 text-cuerpo font-medium text-critico">{formatearEntero(criticos)}</dd></div>
          <div><dt className="text-meta text-gris">Por atender</dt><dd className="mt-1 text-cuerpo text-tinta">{formatearEntero(prioritarios)}</dd></div>
          <div><dt className="flex items-center gap-1 text-meta text-gris"><Users size={13} aria-hidden />Asesores</dt><dd className="mt-1 text-cuerpo text-tinta">{a.asesores}</dd></div>
        </div>
      </dl>
      <div className="mt-5 border-t border-divisor pt-4">
        <div className="flex items-center justify-between text-meta"><span className="text-gris">Cobertura semanal prevista</span><span className="text-tinta">{formatearPorcentaje(cobertura)}</span></div>
        <div className="mt-2 h-1.5 overflow-hidden rounded-full bg-divisor"><div className="h-full rounded-full bg-tinta-2" style={{ width: `${cobertura * 100}%` }} /></div>
      </div>
      <Link
        to={`/cartera?agencia=${encodeURIComponent(a.nombre)}`}
        className="mt-5 inline-flex min-h-11 w-full items-center justify-between gap-2 rounded-control border border-divisor-alto px-4 text-dato text-white hover:bg-hover"
      >
        Ver clientes de la agencia<ArrowRight size={15} aria-hidden />
      </Link>
    </div>
  )
}
