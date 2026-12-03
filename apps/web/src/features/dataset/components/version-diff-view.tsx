import { Campo, SelectorNativo } from '@/features/laboratorio/Campo'
import { Insignia } from '@/features/laboratorio/Insignia'
import type { DatasetVersion, VersionDiff } from '../types'

interface Props {
  versions: DatasetVersion[]
  fromId: string
  toId: string
  onChange: (fromId: string, toId: string) => void
  diff?: VersionDiff | undefined
  loading?: boolean
}

export function VersionDiffView({ versions, fromId, toId, onChange, diff, loading }: Props) {
  const options = versions.map((v) => <option key={v.id} value={v.id}>{`v${v.version}`}</option>)
  return (
    <div className="space-y-6">
      <div className="grid max-w-xl gap-5 sm:grid-cols-2">
        <Campo id="diff-from" etiqueta="Versión inicial">
          <SelectorNativo id="diff-from" value={fromId} onChange={(e) => onChange(e.target.value, toId)}>
            <option value="">Selecciona...</option>
            {options}
          </SelectorNativo>
        </Campo>
        <Campo id="diff-to" etiqueta="Versión final">
          <SelectorNativo id="diff-to" value={toId} onChange={(e) => onChange(fromId, e.target.value)}>
            <option value="">Selecciona...</option>
            {options}
          </SelectorNativo>
        </Campo>
      </div>
      {loading ? <p className="text-dato text-gris">Calculando diferencias...</p> : null}
      {diff ? (
        <ul className="space-y-2 text-dato text-tinta-2">
          <li>
            Cambio en filas:{' '}
            <strong className="text-white">
              {diff.row_count_delta >= 0 ? '+' : ''}
              {diff.row_count_delta}
            </strong>
          </li>
          {diff.added_columns.map((c) => (
            <li key={`a-${c.name}`} className="flex items-center gap-2">
              <Insignia tono="exito">agregada</Insignia> {c.name} ({c.dtype})
            </li>
          ))}
          {diff.removed_columns.map((c) => (
            <li key={`r-${c.name}`} className="flex items-center gap-2">
              <Insignia tono="error">eliminada</Insignia> {c.name} ({c.dtype})
            </li>
          ))}
          {diff.changed_columns.map((c) => (
            <li key={`c-${c.name}`} className="flex items-center gap-2">
              <Insignia>modificada</Insignia> {c.name}: {c.from_dtype} a {c.to_dtype}
            </li>
          ))}
        </ul>
      ) : null}
    </div>
  )
}
