import { PlugsConnectedIcon } from '@phosphor-icons/react'
import { Vacio } from '@/components/Estados'
import { Insignia } from '@/features/laboratorio/Insignia'
import { Celda, Fila, Tabla } from '@/features/laboratorio/Tabla'
import type { Source } from '../types'

export function SourceList({ sources }: { sources: Source[] }) {
  if (sources.length === 0)
    return <Vacio icono={PlugsConnectedIcon} titulo="Aún no hay fuentes" descripcion="Registra una para poder extraer datos." />
  return (
    <Tabla titulo="Fuentes" columnas={['Nombre', 'Tipo', 'Credenciales']}>
      {sources.map((source) => (
        <Fila key={source.id}>
          <Celda className="text-white">{source.name}</Celda>
          <Celda>{source.type}</Celda>
          <Celda>
            <Insignia tono={source.has_credentials ? 'exito' : 'neutro'}>
              {source.has_credentials ? 'Guardadas' : 'Ninguna'}
            </Insignia>
          </Celda>
        </Fila>
      ))}
    </Tabla>
  )
}
