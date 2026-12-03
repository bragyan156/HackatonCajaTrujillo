import { CubeIcon } from '@phosphor-icons/react'
import { Boton } from '@/components/Boton'
import { Vacio } from '@/components/Estados'
import { Seccion } from '@/components/Seccion'
import { Insignia, type TonoInsignia } from '@/features/laboratorio/Insignia'
import type { Model } from '../types'

interface Props {
  models: Model[]
  onChangeStage: (modelId: string, version: number, action: 'promote' | 'archive') => void
  /** Disables promote/archive (read-only profile). */
  readOnly?: boolean
}

function tonoDe(stage: string): TonoInsignia {
  return stage === 'production' ? 'exito' : 'neutro'
}

export function ModelRegistryTable({ models, onChangeStage, readOnly = false }: Props) {
  if (models.length === 0)
    return <Vacio icono={CubeIcon} titulo="Aún no hay modelos" descripcion="Entrena uno primero." />
  return (
    <div>
      {models.map((model) => (
        <Seccion key={model.id} titulo={model.name}>
          <ul className="divide-y divide-divisor rounded-superficie border border-divisor">
            {model.versions.map((v) => (
              <li key={v.id} className="flex flex-wrap items-center gap-4 px-4 py-3 text-dato">
                <span className="numero font-medium text-white">{`v${v.version}`}</span>
                <Insignia tono={tonoDe(v.stage)}>{v.stage}</Insignia>
                <span className="min-w-0 flex-1 truncate text-gris">{v.metrics ? JSON.stringify(v.metrics) : ''}</span>
                <Boton
                  tamano="compacto"
                  disabled={readOnly || v.stage === 'production'}
                  aria-label={`Promover ${model.name} v${v.version}`}
                  onClick={() => onChangeStage(model.id, v.version, 'promote')}
                >
                  Promover
                </Boton>
                <Boton
                  tamano="compacto"
                  variante="discreto"
                  disabled={readOnly || v.stage === 'archived'}
                  aria-label={`Archivar ${model.name} v${v.version}`}
                  onClick={() => onChangeStage(model.id, v.version, 'archive')}
                >
                  Archivar
                </Boton>
              </li>
            ))}
          </ul>
        </Seccion>
      ))}
    </div>
  )
}
