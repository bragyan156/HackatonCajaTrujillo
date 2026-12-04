import { FileTextIcon, ImageIcon } from '@phosphor-icons/react'
import { useState } from 'react'
import { Boton } from '@/components/Boton'
import { useConfirmEvidence, useCorrectExtraction, useEvidence, useEvidenceImageUrl } from '../hooks/use-evidence'
import { toExtractedDataIn, type ReviewValues } from '../schemas/evidence-schema'
import { type Evidence, isExtractionPending, isReviewable, KIND_LABELS } from '../types'
import { EstadoEvidencia } from './EstadoEvidencia'
import { FormularioRevision } from './FormularioRevision'
import { VistaExtraccion } from './VistaExtraccion'

const mensajeDe = (err: unknown) => (err instanceof Error ? err.message : 'No pudimos completar la acción.')

/** One piece of evidence: image, status and, for documents, the data to review. */
export function TarjetaEvidencia({ item, soloLectura }: { item: Evidence; soloLectura: boolean }) {
  // Documents follow their own query, which polls while the extraction is pending.
  const live = useEvidence(item.kind === 'document' ? item.id : undefined)
  const evidence = live.data ?? item
  const imagen = useEvidenceImageUrl(item.id)
  const correccion = useCorrectExtraction(item.id)
  const confirmacion = useConfirmEvidence(item.id)
  const [error, setError] = useState('')

  async function guardar(values: ReviewValues) {
    setError('')
    try { await correccion.mutateAsync(toExtractedDataIn(values, evidence.extraction?.warnings ?? [])) }
    catch (err) { setError(mensajeDe(err)) }
  }
  async function confirmar() {
    setError('')
    try { await confirmacion.mutateAsync() }
    catch (err) { setError(mensajeDe(err)) }
  }

  const revisable = !soloLectura && isReviewable(evidence)
  return (
    <li className="rounded-superficie border border-divisor bg-superficie p-4">
      <div className="flex items-start gap-3">
        {evidence.kind === 'photo' ? <ImageIcon size={20} className="mt-0.5 shrink-0 text-gris" aria-hidden /> : <FileTextIcon size={20} className="mt-0.5 shrink-0 text-gris" aria-hidden />}
        <div className="min-w-0 flex-1">
          <p className="break-words text-dato text-white">{KIND_LABELS[evidence.kind]}</p>
          {evidence.description ? <p className="mt-1 break-words text-dato text-tinta-2">{evidence.description}</p> : null}
          <p className="mt-1 text-meta text-gris">{new Date(evidence.created_at).toLocaleDateString('es-PE')}</p>
        </div>
        <EstadoEvidencia status={evidence.status} />
      </div>
      {imagen.data ? (
        <a href={imagen.data} target="_blank" rel="noreferrer" className="mt-4 inline-block">
          <img src={imagen.data} alt={`Imagen de la evidencia de ${evidence.client_code}`} className="max-h-48 rounded-control object-contain" />
        </a>
      ) : null}
      {isExtractionPending(evidence.status) ? <p aria-live="polite" className="mt-4 text-dato text-tinta-2">Leyendo los datos de la imagen…</p> : null}
      {evidence.status === 'failed' ? (
        <p className="mt-4 text-dato text-critico">
          No se pudieron leer los datos: {evidence.error ?? 'error desconocido'}.{revisable ? ' Puedes digitarlos a mano.' : ''}
        </p>
      ) : null}
      {revisable ? (
        <div className="mt-5">
          <FormularioRevision key={evidence.updated_at} evidence={evidence} onSubmit={guardar} error={error} />
          {evidence.status === 'needs_review' ? (
            <div className="mt-4 border-t border-divisor pt-4">
              <Boton variante="acento" tamano="compacto" disabled={confirmacion.isPending} onClick={() => void confirmar()}>Confirmar datos</Boton>
              <p className="mt-2 text-meta text-gris">Solo los datos confirmados cuentan en los resúmenes.</p>
            </div>
          ) : null}
        </div>
      ) : evidence.extraction && evidence.kind === 'document' ? (
        <div className="mt-5"><VistaExtraccion data={evidence.extraction} /></div>
      ) : null}
      {!revisable && error ? <p role="alert" className="mt-3 text-dato text-critico">{error}</p> : null}
    </li>
  )
}
