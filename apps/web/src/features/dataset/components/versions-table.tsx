import { Boton } from '@/components/Boton'
import { Insignia } from '@/features/laboratorio/Insignia'
import { Celda, Fila, Tabla } from '@/features/laboratorio/Tabla'
import { formatDate } from '@/lib/format'
import type { DatasetVersion } from '../types'

interface Props {
  versions: DatasetVersion[]
  selectedId?: string | undefined
  onSelect?: ((version: DatasetVersion) => void) | undefined
}

export function VersionsTable({ versions, selectedId, onSelect }: Props) {
  if (versions.length === 0)
    return <p className="text-dato text-gris">Aún no hay versiones. Sube un CSV.</p>
  return (
    <Tabla titulo="Versiones" columnas={['Versión', 'Etapa', 'Filas', 'Columnas', 'Checksum', 'Creada', '']}>
      {versions.map((version) => (
        <Fila key={version.id} seleccionada={version.id === selectedId}>
          <Celda className="text-white">{`v${version.version}`}</Celda>
          <Celda>
            <Insignia>{version.stage}</Insignia>
          </Celda>
          <Celda>{version.row_count}</Celda>
          <Celda>{version.schema_snapshot.columns.length}</Celda>
          <Celda>
            <span title={version.checksum}>{version.checksum.slice(0, 8)}</span>
          </Celda>
          <Celda>{formatDate(version.created_at)}</Celda>
          <Celda>
            {onSelect ? (
              <Boton tamano="compacto" onClick={() => onSelect(version)}>
                Vista previa
              </Boton>
            ) : null}
          </Celda>
        </Fila>
      ))}
    </Tabla>
  )
}
