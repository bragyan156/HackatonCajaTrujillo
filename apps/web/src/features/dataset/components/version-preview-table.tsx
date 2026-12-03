import { Celda, Fila, Tabla } from '@/features/laboratorio/Tabla'
import type { VersionPreview } from '../types'

export function VersionPreviewTable({ preview }: { preview: VersionPreview }) {
  return (
    <Tabla titulo="Vista previa" columnas={preview.columns}>
      {preview.rows.map((row, index) => (
        <Fila key={index}>
          {preview.columns.map((column) => (
            <Celda key={column}>{String(row[column] ?? '')}</Celda>
          ))}
        </Fila>
      ))}
    </Tabla>
  )
}
