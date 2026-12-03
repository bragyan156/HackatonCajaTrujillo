import { useState, type FormEvent } from 'react'
import { Link, useSearchParams } from 'react-router'
import { ArrowUpRightIcon, FileTextIcon, PhoneIcon, UploadSimpleIcon } from '@phosphor-icons/react'
import { Encabezado } from '@/components/Seccion'
import { Pestanas } from '@/components/Pestanas'
import { Selector } from '@/components/Selector'
import { Boton } from '@/components/Boton'
import { Semaforo } from '@/components/Semaforo'
import { EstadoGestion } from '@/components/EstadoGestion'
import { useCartera, useOperaciones } from '@/app/operaciones-contexto'
import { casoDe, ESTADOS, ALTERNATIVAS } from '@/lib/gestion'
import type { ClienteCartera, EstadoGestion as Estado } from '@/lib/api/types'
import { formatearSoles } from '@/lib/formato'

export function Gestiones() {
  const cartera = useCartera()
  const [estado, setEstado] = useState('todos')
  const [params, setParams] = useSearchParams()
  const clientes = cartera.filter((c) => estado === 'todos' || c.estadoGestion === estado).sort((a, b) => b.perdidaProxy - a.perdidaProxy)
  const seleccionado = clientes.find((c) => c.clienteId === params.get('cliente')) ?? clientes[0]

  return (
    <div className="mx-auto max-w-6xl">
      <Encabezado titulo="Gestiones preventivas" etiqueta={`${cartera.filter((c) => c.estadoGestion !== 'cerrado').length} casos abiertos`} />
      <div className="mb-6 max-w-xs"><Selector etiqueta="Estado de gestión" valor={estado} cambiar={setEstado} opciones={[{ valor: 'todos', etiqueta: 'Todos los estados' }, ...Object.entries(ESTADOS).map(([valor, etiqueta]) => ({ valor, etiqueta }))]} /></div>
      <div className="grid gap-6 lg:grid-cols-[300px_minmax(0,1fr)]">
        <nav aria-label="Casos de gestión" className="max-h-[260px] overflow-y-auto rounded-superficie border border-divisor bg-superficie lg:sticky lg:top-24 lg:max-h-[70dvh]">
          {clientes.length === 0 ? <p className="p-6 text-dato text-gris">Sin casos en este estado.</p> : clientes.map((c) => (
            <button key={c.clienteId} type="button" onClick={() => setParams({ cliente: c.clienteId }, { replace: true })} aria-current={seleccionado?.clienteId === c.clienteId ? 'true' : undefined} className={`block w-full border-b border-divisor p-4 text-left last:border-b-0 hover:bg-hover ${seleccionado?.clienteId === c.clienteId ? 'bg-hover' : ''}`}>
              <span className="block text-dato font-medium text-white">{c.negocio}</span>
              <span className="mt-1 block text-meta text-gris">{c.distrito} · {c.asesor}</span>
              <span className="mt-3 flex flex-wrap items-center justify-between gap-2"><Semaforo nivel={c.nivelRiesgo} /><EstadoGestion estado={c.estadoGestion} /></span>
            </button>
          ))}
        </nav>
        {seleccionado ? <DetalleGestion key={seleccionado.clienteId} cliente={seleccionado} /> : <div />}
      </div>
    </div>
  )
}

export function DetalleGestion({ cliente }: { cliente: ClienteCartera }) {
  const { casos, registrar, adjuntar, revisar } = useOperaciones()
  const caso = casoDe(casos, cliente.clienteId)
  const [tab, setTab] = useState('actividad')
  const [accion, setAccion] = useState('contacto')
  const [observacion, setObservacion] = useState('')
  const [alternativa, setAlternativa] = useState<string>(ALTERNATIVAS[0] ?? '')
  const [fecha, setFecha] = useState('')
  const [mensaje, setMensaje] = useState('')
  const [error, setError] = useState('')
  const [subiendo, setSubiendo] = useState(false)
  const [fechaMinima] = useState(() => new Date().toISOString().slice(0, 10))
  const cerrado = caso.estado === 'cerrado'

  function guardar(e: FormEvent) {
    e.preventDefault()
    setError('')
    setMensaje('')
    const acciones: Record<string, { titulo: string; estado: Estado }> = {
      contacto: { titulo: 'Contacto registrado', estado: ['pendiente', 'asignado'].includes(caso.estado) ? 'contactado' : caso.estado },
      evidencia: { titulo: 'Evidencia solicitada', estado: 'esperando-evidencia' },
      evaluacion: { titulo: 'Evaluación registrada', estado: 'en-evaluacion' },
      propuesta: { titulo: 'Alternativa propuesta', estado: 'intervencion-registrada' },
      seguimiento: { titulo: 'Seguimiento registrado', estado: 'seguimiento' },
      cerrar: { titulo: 'Gestión cerrada', estado: 'cerrado' },
      reabrir: { titulo: 'Gestión reabierta', estado: 'asignado' },
    }
    try {
      const elegida = cerrado ? 'reabrir' : accion
      if (!observacion.trim()) throw new Error('Registra una observación para continuar.')
      if (elegida === 'seguimiento' && !fecha) throw new Error('Indica la próxima fecha de revisión.')
      const a = acciones[elegida]!
      registrar(cliente.clienteId, a.titulo, elegida === 'propuesta' ? `${alternativa}. ${observacion}` : observacion, a.estado, {
        ...(elegida === 'propuesta' ? { alternativa } : {}),
        ...(fecha ? { proximaRevision: fecha } : {}),
      })
      setMensaje(a.titulo)
      setObservacion('')
      setFecha('')
      setAccion(accion === 'cerrar' ? 'reabrir' : 'contacto')
    } catch (err) { setError(err instanceof Error ? err.message : 'No pudimos guardar el registro.') }
  }

  async function cargar(archivo: File | undefined) {
    if (!archivo) return
    setSubiendo(true)
    setError('')
    setMensaje('')
    try { await adjuntar(cliente.clienteId, archivo); setMensaje('Evidencia guardada en este navegador') }
    catch (err) { setError(err instanceof Error ? err.message : 'No pudimos guardar el archivo.') }
    finally { setSubiendo(false) }
  }

  return (
    <section aria-label={`Gestión de ${cliente.negocio}`} className="min-w-0">
      <div className="mb-6 flex flex-wrap items-start justify-between gap-4">
        <div><h2 className="text-seccion">{cliente.negocio}</h2><p className="mt-2 text-dato text-gris">{cliente.distrito} · {formatearSoles(cliente.saldoCapital)}</p></div>
        <Link to={`/cartera/${cliente.clienteId}`} className="inline-flex items-center gap-2 text-dato text-tinta-2 hover:text-white">Expediente<ArrowUpRightIcon size={16} aria-hidden /></Link>
      </div>
      <div className="mb-6 flex flex-wrap items-center gap-3"><EstadoGestion estado={caso.estado} />{caso.proximaRevision ? <span className="text-meta text-tinta-2">Próxima revisión: {caso.proximaRevision}</span> : null}</div>
      <Pestanas etiqueta="Detalle de gestión" items={[{ id: 'actividad', titulo: 'Actividad' }, { id: 'evidencias', titulo: `Evidencias ${caso.evidencias.length}` }, { id: 'decision', titulo: 'Alternativas' }]} valor={tab} cambiar={(id) => { setTab(id); if (id === 'decision' && !cerrado) setAccion('propuesta') }}>
        {tab === 'evidencias' ? (
          <div>
            <label className="mb-6 flex cursor-pointer items-center gap-3 rounded-superficie border border-dashed border-divisor-alto p-5 text-dato text-tinta-2">
              <UploadSimpleIcon size={22} aria-hidden /><span>{subiendo ? 'Guardando archivo…' : 'Adjuntar evidencia de demostración'}<span className="mt-1 block text-meta text-gris">JPG, PNG o PDF · hasta 1,5 MB</span></span>
              <input type="file" aria-label="Adjuntar evidencia" accept="image/jpeg,image/png,application/pdf" disabled={subiendo || cerrado} className="sr-only" onChange={(e) => { void cargar(e.target.files?.[0]); e.target.value = '' }} />
            </label>
            <ul className="space-y-4">{caso.evidencias.map((ev) => <li key={ev.id} className="rounded-superficie border border-divisor bg-superficie p-4">
              <div className="flex items-start gap-3"><FileTextIcon size={20} className="shrink-0 text-gris" aria-hidden /><div className="min-w-0 flex-1"><p className="break-words text-dato text-white">{ev.nombre}</p><p className="mt-1 text-meta text-gris">{ev.revision === 'pendiente' ? 'Por revisar' : ev.revision === 'validada' ? 'Validada por el asesor' : 'Requiere nueva evidencia'}</p></div><a href={ev.contenido} download={ev.nombre} className="text-meta text-tinta-2 underline">Descargar</a></div>
              {ev.tipo.startsWith('image/') ? <img src={ev.contenido} alt={`Evidencia: ${ev.nombre}`} className="mt-4 max-h-48 rounded-control object-contain" /> : null}
              {!cerrado && ev.revision === 'pendiente' ? <div className="mt-4 flex flex-wrap gap-2">{(['validada', 'rechazada'] as const).map((r) => <Boton key={r} tamano="compacto" onClick={() => { try { revisar(cliente.clienteId, ev.id, r); setMensaje('Revisión guardada') } catch (err) { setError(String(err)) } }}>{r === 'validada' ? 'Validar evidencia' : 'Pedir nueva evidencia'}</Boton>)}</div> : null}
            </li>)}</ul>
            {caso.evidencias.length === 0 ? <p className="py-6 text-dato text-gris">Aún no hay archivos adjuntos.</p> : null}
          </div>
        ) : (
          <>
            {tab === 'decision' && caso.alternativa ? <p className="mb-6 rounded-control bg-superficie p-4 text-dato text-tinta-2">Propuesta registrada: <span className="text-white">{caso.alternativa}</span></p> : null}
            <form onSubmit={guardar} className="mb-8 space-y-4">
              <Selector etiqueta="Acción de gestión" valor={cerrado ? 'reabrir' : accion} cambiar={setAccion} opciones={cerrado ? [{ valor: 'reabrir', etiqueta: 'Reabrir gestión' }] : [
                { valor: 'contacto', etiqueta: 'Registrar contacto' },
                { valor: 'evidencia', etiqueta: 'Solicitar evidencia' },
                { valor: 'evaluacion', etiqueta: 'Registrar evaluación' },
                { valor: 'propuesta', etiqueta: 'Proponer alternativa' },
                { valor: 'seguimiento', etiqueta: 'Registrar seguimiento' },
                { valor: 'cerrar', etiqueta: 'Cerrar gestión' },
              ]} />
              {accion === 'propuesta' && !cerrado ? <Selector etiqueta="Alternativa propuesta" valor={alternativa} cambiar={setAlternativa} opciones={ALTERNATIVAS.map((a) => ({ valor: a, etiqueta: a }))} /> : null}
              <label className="block text-meta text-tinta-2">Observación<textarea aria-label="Observación" required maxLength={1500} rows={3} className="campo mt-2 resize-y" value={observacion} onChange={(e) => setObservacion(e.target.value)} /></label>
              {accion === 'seguimiento' && !cerrado ? <label className="block text-meta text-tinta-2">Próxima revisión<input aria-label="Próxima revisión" type="date" required min={fechaMinima} className="campo mt-2" value={fecha} onChange={(e) => setFecha(e.target.value)} /></label> : null}
              <Boton type="submit" variante="principal"><PhoneIcon size={16} aria-hidden />Guardar registro</Boton>
            </form>
            {tab === 'actividad' ? <ol className="space-y-5 border-t border-divisor pt-6">{[...caso.historial].reverse().map((ev) => <li key={ev.id} className="border-l border-divisor-alto pl-4"><p className="text-dato font-medium text-white">{ev.accion}</p><p className="mt-1 break-words text-dato text-tinta-2">{ev.detalle}</p><p className="mt-2 text-meta text-gris">{ev.responsable} · {new Date(ev.fecha).toLocaleString('es-PE')}</p></li>)}{caso.historial.length === 0 ? <li className="text-dato text-gris">Sin actividad registrada en este navegador.</li> : null}</ol> : null}
          </>
        )}
      </Pestanas>
      {mensaje ? <p role="status" className="mt-5 text-dato text-bajo">{mensaje}</p> : null}
      {error ? <p role="alert" className="mt-5 text-dato text-critico">{error}</p> : null}
    </section>
  )
}
