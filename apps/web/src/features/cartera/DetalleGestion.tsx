import { useEffect, useState, type FormEvent } from 'react'
import { useSearchParams } from 'react-router'
import { PhoneIcon } from '@phosphor-icons/react'
import { Pestanas } from '@/components/Pestanas'
import { Selector } from '@/components/Selector'
import { Boton } from '@/components/Boton'
import { useOperaciones } from '@/app/operaciones-contexto'
import { useSesion } from '@/app/sesion'
import { EvidenciaCliente } from '@/features/evidence/components/EvidenciaCliente'
import { useEvidenceList } from '@/features/evidence/hooks/use-evidence'
import { casoDe, ALTERNATIVAS } from '@/lib/gestion'
import type { ClienteCartera, EstadoGestion as Estado } from '@/lib/api/types'

export function DetalleGestion({ cliente }: { cliente: ClienteCartera }) {
  const { casos, registrar } = useOperaciones()
  const { soloLectura } = useSesion()
  const [params] = useSearchParams()
  const evidencias = useEvidenceList({ client_code: cliente.clienteId })
  const caso = casoDe(casos, cliente.clienteId)
  const [tab, setTab] = useState(() => params.get('seccion') === 'evidencias' ? 'evidencias' : 'actividad')
  const seccionSolicitada = params.get('seccion')
  useEffect(() => {
    if (seccionSolicitada === 'evidencias') setTab('evidencias')
  }, [seccionSolicitada])
  const [accion, setAccion] = useState('contacto')
  const [observacion, setObservacion] = useState('')
  const [alternativa, setAlternativa] = useState<string>(ALTERNATIVAS[0] ?? '')
  const [fecha, setFecha] = useState('')
  const [mensaje, setMensaje] = useState('')
  const [error, setError] = useState('')
  const [fechaMinima] = useState(() => new Date().toISOString().slice(0, 10))
  const cerrado = caso.estado === 'cerrado'

  function guardar(e: FormEvent) {
    e.preventDefault()
    setError('')
    setMensaje('')
    if (soloLectura) {
      setError('Tu perfil no permite registrar gestiones.')
      return
    }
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

  return (
    <section aria-label={`Gestión de ${cliente.negocio}`} className="min-w-0">
      {caso.proximaRevision ? <p className="mb-6 text-meta text-tinta-2">Próxima revisión: {caso.proximaRevision}</p> : null}
      <Pestanas etiqueta="Detalle de gestión" items={[{ id: 'actividad', titulo: 'Actividad' }, { id: 'evidencias', titulo: `Evidencias ${evidencias.data?.length ?? 0}` }, { id: 'decision', titulo: 'Alternativas' }]} valor={tab} cambiar={(id) => { setTab(id); if (id === 'decision' && !cerrado) setAccion('propuesta') }}>
        {tab === 'evidencias' ? (
          <EvidenciaCliente clientCode={cliente.clienteId} soloLectura={soloLectura} />
        ) : (
          <>
            {tab === 'decision' && caso.alternativa ? <p className="mb-6 rounded-control bg-superficie p-4 text-dato text-tinta-2">Propuesta registrada: <span className="text-white">{caso.alternativa}</span></p> : null}
            {!soloLectura ? <form onSubmit={guardar} className="mb-8 space-y-4">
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
            </form> : <p className="mb-6 text-dato text-gris">Tu perfil puede consultar la gestión, pero no registrar acciones.</p>}
            {tab === 'actividad' ? <ol className="space-y-5 border-t border-divisor pt-6">{[...caso.historial].reverse().map((ev) => <li key={ev.id} className="border-l border-divisor-alto pl-4"><p className="text-dato font-medium text-white">{ev.accion}</p><p className="mt-1 break-words text-dato text-tinta-2">{ev.detalle}</p><p className="mt-2 text-meta text-gris">{ev.responsable} · {new Date(ev.fecha).toLocaleString('es-PE')}</p></li>)}{caso.historial.length === 0 ? <li className="text-dato text-gris">Sin actividad registrada en este navegador.</li> : null}</ol> : null}
          </>
        )}
      </Pestanas>
      {mensaje ? <p role="status" className="mt-5 text-dato text-bajo">{mensaje}</p> : null}
      {error ? <p role="alert" className="mt-5 text-dato text-critico">{error}</p> : null}
    </section>
  )
}
