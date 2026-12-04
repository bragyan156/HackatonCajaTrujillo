import { useCallback, useMemo, useState } from 'react'
import { Link } from 'react-router'
import { ArrowUpRightIcon, CloudRainIcon, CloudSlashIcon, RoadHorizonIcon, WarningCircleIcon } from '@phosphor-icons/react'
import { Encabezado, Seccion } from '@/components/Seccion'
import { Pestanas } from '@/components/Pestanas'
import { PanelLateral } from '@/components/PanelLateral'
import { Selector } from '@/components/Selector'
import { Semaforo } from '@/components/Semaforo'
import { Boton } from '@/components/Boton'
import { Cargando, Vacio } from '@/components/Estados'
import { VIGILANCIA, FUENTES } from '@/lib/mock/vigilancia'
import { AGENCIAS } from '@/lib/mock/zona'
import { HORIZONTES, PELIGROS, type Horizonte, type Peligro, type Prediccion } from '@/lib/mock/prediccion'
import { formatearEntero, formatearFechaCorta, formatearPorcentaje, formatearSoles } from '@/lib/formato'
import { useSesion } from '@/app/sesion'
import { useCartera } from '@/app/operaciones-contexto'
import { MapaAgencias } from '@/features/dashboard/MapaAgencias'
import { DetallePrediccion } from './PrediccionAgencia'
import { aPrediccion, etiquetaFuente, PELIGRO_A_API } from './prediccion'
import { isHazardNotSupported, useRiskForecast } from './hooks/use-risk-forecast'

const UBIGEOS = AGENCIAS.map((a) => a.ubigeo)

export function MonitorRiesgos() {
  const [tipo, setTipo] = useState('clima')
  const [seleccionado, setSeleccionado] = useState<(typeof VIGILANCIA)[number] | null>(null)
  const [peligro, setPeligro] = useState<Peligro>('lluvias')
  const [horizonte, setHorizonte] = useState<Horizonte>(30)
  const cerrar = useCallback(() => setSeleccionado(null), [])
  const { perfil } = useSesion()
  const cartera = useCartera()
  const visibles = VIGILANCIA.filter((v) => v.tipo === tipo && (perfil.id === 'jefe' || cartera.some((c) => v.zona.includes(c.distrito) || v.zona.includes(c.agencia))))

  const ambito = perfil.id === 'asesor' ? cartera[0]?.agencia : undefined
  const agenciasVisibles = useMemo(() => AGENCIAS.filter((a) => !ambito || a.nombre === ambito), [ambito])
  const forecast = useRiskForecast(PELIGRO_A_API[peligro], horizonte, UBIGEOS)
  const predicciones = useMemo(() => {
    const lote = forecast.data
    if (!lote || lote.hazard !== PELIGRO_A_API[peligro] || lote.horizon_days !== horizonte) return null
    const porUbigeo = new Map(lote.forecasts.map((f) => [f.ubigeo, f]))
    const resultado: Record<string, Prediccion> = {}
    for (const agencia of AGENCIAS) {
      const pronostico = porUbigeo.get(agencia.ubigeo)
      if (pronostico) resultado[agencia.agenciaId] = aPrediccion(agencia, pronostico)
    }
    return resultado
  }, [forecast.data, peligro, horizonte])
  const valores = useMemo(
    () => (predicciones ? Object.fromEntries(Object.entries(predicciones).map(([id, p]) => [id, p.probabilidad])) : undefined),
    [predicciones],
  )
  const conPrediccion = predicciones ? agenciasVisibles.filter((a) => predicciones[a.agenciaId]) : []
  const expuestas = predicciones ? conPrediccion.filter((a) => predicciones[a.agenciaId]!.probabilidad >= 0.5) : []
  const promedio = predicciones && conPrediccion.length ? conPrediccion.reduce((s, a) => s + predicciones[a.agenciaId]!.probabilidad, 0) / conPrediccion.length : 0
  const saldoExpuesto = predicciones ? conPrediccion.reduce((s, a) => s + predicciones[a.agenciaId]!.saldo, 0) : 0
  const clientesExpuestos = predicciones ? conPrediccion.reduce((s, a) => s + predicciones[a.agenciaId]!.clientes, 0) : 0
  const nombrePeligro = PELIGROS.find((p) => p.id === peligro)?.etiqueta

  return (
    <div className="mx-auto max-w-6xl">
      <Encabezado
        etiqueta={forecast.data ? `Zona Norte · ${etiquetaFuente(forecast.data)}` : 'Zona Norte'}
        titulo="Monitor de riesgos"
        acciones={<Link to={`/cartera?riesgo=critico${ambito ? `&agencia=${encodeURIComponent(ambito)}` : ''}`} className="inline-flex min-h-11 items-center text-dato text-tinta-2 hover:text-white">Ver cartera prioritaria</Link>}
      />
      <div id="mapa-calor" className="scroll-mt-24 space-y-6">
        <div className="rounded-superficie border border-divisor bg-superficie p-5 sm:p-6">
          <div className="grid gap-5 lg:grid-cols-[minmax(0,1fr)_auto] lg:items-end">
            <div>
              <p className="text-meta text-gris">Ventana de predicción</p>
              <h2 className="mt-1 text-subtitulo">{nombrePeligro} en los próximos {horizonte} días</h2>
              <p className="mt-2 max-w-xl text-dato text-tinta-2">
                {predicciones
                  ? agenciasVisibles.length === 1
                    ? `${expuestas.length ? 'La agencia supera' : 'La agencia no supera'} el 50 % de probabilidad de afectación.`
                    : `${expuestas.length} de ${agenciasVisibles.length} agencias superan el 50 % de probabilidad de afectación.`
                  : null}
                {' '}Cambia el peligro o el horizonte para actualizar el mapa y el detalle.
              </p>
            </div>
            <div className="grid gap-4 sm:grid-cols-2 lg:w-[420px]">
              <Selector etiqueta="Peligro" valor={peligro} cambiar={(v) => setPeligro(v as Peligro)} opciones={PELIGROS.map((p) => ({ valor: p.id, etiqueta: p.etiqueta }))} />
              <Selector etiqueta="Horizonte" valor={String(horizonte)} cambiar={(v) => setHorizonte(Number(v) as Horizonte)} opciones={HORIZONTES.map((h) => ({ valor: String(h.dias), etiqueta: h.etiqueta }))} />
            </div>
          </div>
          {predicciones ? (
            <dl className="mt-5 grid grid-cols-2 gap-4 border-t border-divisor pt-5 sm:grid-cols-4">
              <div><dt className="text-meta text-gris">Probabilidad promedio</dt><dd className="numero mt-1 text-seccion text-white">{formatearPorcentaje(promedio)}</dd></div>
              <div><dt className="text-meta text-gris">Agencias sobre 50 %</dt><dd className="numero mt-1 text-seccion text-white">{expuestas.length}</dd></div>
              <div><dt className="text-meta text-gris">Clientes expuestos</dt><dd className="numero mt-1 text-seccion text-white">{formatearEntero(clientesExpuestos)}</dd></div>
              <div><dt className="text-meta text-gris">Saldo expuesto</dt><dd className="numero mt-1 text-seccion text-white">{formatearSoles(saldoExpuesto)}</dd></div>
            </dl>
          ) : null}
        </div>
        {!predicciones && !forecast.isError ? <Cargando etiqueta="Consultando el modelo de predicción" /> : null}
        {forecast.isError && isHazardNotSupported(forecast.error) ? (
          <Vacio icono={CloudSlashIcon} titulo="Este peligro aún no tiene un modelo de predicción" descripcion="Por ahora el modelo cubre lluvias intensas. Elige otro peligro para ver la predicción." />
        ) : null}
        {forecast.isError && !isHazardNotSupported(forecast.error) ? (
          <Vacio
            icono={WarningCircleIcon}
            titulo="No pudimos obtener la predicción del modelo"
            descripcion="Revisa tu conexión e inténtalo de nuevo."
            accion={<Boton onClick={() => void forecast.refetch()}>Reintentar</Boton>}
          />
        ) : null}
        {predicciones ? (
          <MapaAgencias
            key={perfil.id}
            ambito={ambito}
            valores={valores}
            detalle={(agencia) => predicciones[agencia.agenciaId] ? (
              <DetallePrediccion agencia={agencia} prediccion={predicciones[agencia.agenciaId]!} horizonte={horizonte} peligro={peligro} />
            ) : null}
          />
        ) : null}
      </div>
      <div id="vigilancia" className="scroll-mt-24">
        <Seccion titulo="Escenarios de vigilancia">
          <Pestanas etiqueta="Tipo de vigilancia" items={[{ id: 'clima', titulo: 'Clima' }, { id: 'via', titulo: 'Interrupciones viales' }]} valor={tipo} cambiar={setTipo}>
          <ul className="mb-10 divide-y divide-divisor border-t border-divisor">
            {visibles.map((v) => {
              const Icono = tipo === 'clima' ? CloudRainIcon : RoadHorizonIcon
              return (
                <li key={v.id}>
                  <button type="button" onClick={() => setSeleccionado(v)} aria-haspopup="dialog" className="flex w-full items-start gap-4 py-6 text-left hover:bg-superficie">
                    <Icono weight="duotone" className="mt-1 size-6 shrink-0 text-tinta-2" aria-hidden />
                    <span className="min-w-0 flex-1"><span className="block text-cuerpo font-medium text-white">{v.titulo}</span><span className="mt-2 block text-dato text-gris">{v.zona}</span></span>
                    <span className="hidden text-meta text-gris sm:block">{formatearFechaCorta(v.fecha)}</span>
                    <Semaforo nivel={v.nivel} />
                  </button>
                </li>
              )
            })}
          </ul>
          {visibles.length === 0 ? <p className="mb-10 text-dato text-gris">Sin escenarios de este tipo en tu ámbito.</p> : null}
          </Pestanas>
        </Seccion>
      </div>
      <Seccion titulo="Fuentes públicas">
        <div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-4">
          {FUENTES.map((f) => <a key={f.nombre} href={f.url} target="_blank" rel="noreferrer" className="rounded-superficie border border-divisor bg-superficie p-5 hover:bg-hover"><span className="flex justify-between font-medium text-white">{f.nombre}<ArrowUpRightIcon size={17} aria-hidden /></span><span className="mt-2 block text-meta text-gris">{f.uso}</span></a>)}
        </div>
      </Seccion>
      {seleccionado ? <PanelLateral titulo={seleccionado.titulo} subtitulo={seleccionado.zona} cerrar={cerrar}>
        <Semaforo nivel={seleccionado.nivel} />
        <p className="my-6 text-dato leading-relaxed text-tinta-2">{seleccionado.detalle}</p>
        <div className="flex flex-wrap gap-3">
          <Link to="/cartera" className="inline-flex min-h-11 items-center rounded-control bg-rojo-hondo px-4 text-dato text-white">Ver cartera</Link>
          <Link to="/clima#mapa-calor" onClick={cerrar} className="inline-flex min-h-11 items-center rounded-control border border-divisor-alto px-4 text-dato text-white">Ver predicción territorial</Link>
        </div>
      </PanelLateral> : null}
    </div>
  )
}
