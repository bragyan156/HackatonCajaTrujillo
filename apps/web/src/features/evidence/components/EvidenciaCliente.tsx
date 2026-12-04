import { Cargando } from '@/components/Estados'
import { useEvidenceList } from '../hooks/use-evidence'
import { SubirEvidencia } from './SubirEvidencia'
import { TarjetaEvidencia } from './TarjetaEvidencia'

/** Evidence of one client: upload (unless read-only) and the real list with its review flow. */
export function EvidenciaCliente({ clientCode, soloLectura }: { clientCode: string; soloLectura: boolean }) {
  const lista = useEvidenceList({ client_code: clientCode })
  return (
    <div>
      {soloLectura ? null : <SubirEvidencia clientCode={clientCode} />}
      {lista.isPending ? <Cargando etiqueta="Cargando evidencias" /> : null}
      {lista.isError ? <p role="alert" className="text-dato text-critico">No pudimos cargar las evidencias.</p> : null}
      {lista.data && lista.data.length > 0 ? (
        <ul aria-label="Evidencias del cliente" className="space-y-4">
          {lista.data.map((item) => <TarjetaEvidencia key={item.id} item={item} soloLectura={soloLectura} />)}
        </ul>
      ) : null}
      {lista.data?.length === 0 ? <p className="py-6 text-dato text-gris">Aún no hay evidencias de este cliente.</p> : null}
    </div>
  )
}
