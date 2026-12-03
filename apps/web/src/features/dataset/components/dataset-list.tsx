import { DatabaseIcon } from '@phosphor-icons/react'
import { Link } from 'react-router'
import { Vacio } from '@/components/Estados'
import { Celda, Fila, Tabla } from '@/features/laboratorio/Tabla'
import { formatDate } from '@/lib/format'
import type { Dataset } from '../types'

export function DatasetList({ datasets }: { datasets: Dataset[] }) {
  if (datasets.length === 0)
    return <Vacio icono={DatabaseIcon} titulo="Aún no hay datasets" descripcion="Crea el primero con el formulario de arriba." />
  return (
    <Tabla titulo="Datasets" columnas={['Nombre', 'Descripción', 'Última versión', 'Creado']}>
      {datasets.map((dataset) => (
        <Fila key={dataset.id}>
          <Celda>
            <Link className="font-medium text-white hover:underline" to={`/datasets/${dataset.id}`}>
              {dataset.name}
            </Link>
          </Celda>
          <Celda>{dataset.description ?? '-'}</Celda>
          <Celda>{dataset.latest_version ? `v${dataset.latest_version}` : '-'}</Celda>
          <Celda>{formatDate(dataset.created_at)}</Celda>
        </Fila>
      ))}
    </Tabla>
  )
}
