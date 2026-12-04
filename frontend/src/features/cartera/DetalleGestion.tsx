import { useState, type FormEvent } from 'react'
import { useSearchParams } from 'react-router-dom'
import { FileTextIcon, PhoneIcon, UploadSimpleIcon } from '@phosphor-icons/react'
import { Pestanas } from '@/components/Pestanas'
import { Selector } from '@/components/Selector'
import { Boton } from '@/components/Boton'
import { useOperaciones } from '@/app/operaciones-contexto'
import { ALTERNATIVAS } from '@/lib/gestion'
import type { ClienteCartera, EstadoGestion as Estado } from '@/lib/api/types'

export function DetalleGestion({ cliente }: { cliente: ClienteCartera }) {
  const { casos, registrar, adjuntar, revisar } = useOperaciones()
  const caso = casos[cliente.clienteId]
  const [params] = useSearchParams()
  const [tab, setTab] = useState(() => params.get('seccion') === 'evidencias' ? 'evidencias' : 'actividad')
  const [accion, setAccion] = useState('contacto')
  const [observacion, setObservacion] = useState('')
  const [alternativa, setAlternativa] = useState(ALTERNATIVAS[0])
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
      const a = acciones[elegida]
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
      {caso.proximaRevision ? <p className="mb-6 text-meta text-tinta-2">Próxima revisión: {caso.proximaRevision}</p> : null}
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
