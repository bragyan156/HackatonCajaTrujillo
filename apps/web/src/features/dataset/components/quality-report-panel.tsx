import type { DatasetVersion } from '../types'

function display(value: unknown): string {
  return typeof value === 'object' && value !== null ? JSON.stringify(value) : String(value)
}

export function QualityReportPanel({ version }: { version: DatasetVersion | undefined }) {
  const report = version?.quality_report
  return (
    <div>
      <h3 className="mb-4 text-cuerpo font-medium text-tinta">
        Reporte de calidad{version ? ` (v${version.version})` : ''}
      </h3>
      {report && Object.keys(report).length > 0 ? (
        <dl className="grid grid-cols-[max-content_1fr] gap-x-6 gap-y-2 text-dato">
          {Object.entries(report).map(([key, value]) => (
            <div key={key} className="contents">
              <dt className="font-medium text-tinta">{key}</dt>
              <dd className="text-tinta-2">{display(value)}</dd>
            </div>
          ))}
        </dl>
      ) : (
        <p className="text-dato text-gris">Esta versión no tiene reporte de calidad.</p>
      )}
    </div>
  )
}
