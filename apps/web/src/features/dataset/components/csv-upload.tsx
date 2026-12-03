import { useState } from 'react'
import { Boton } from '@/components/Boton'
import { Campo } from '@/features/laboratorio/Campo'
import { AvisoError } from '@/features/laboratorio/EstadoConsulta'

interface Props {
  onUpload: (file: File) => void
  pending?: boolean
  error?: string | undefined
}

export function CsvUpload({ onUpload, pending = false, error }: Props) {
  const [file, setFile] = useState<File | null>(null)
  return (
    <form
      className="grid max-w-xl gap-5"
      onSubmit={(event) => {
        event.preventDefault()
        if (file) onUpload(file)
      }}
    >
      <Campo id="csv-file" etiqueta="Archivo CSV">
        <input
          id="csv-file"
          type="file"
          accept=".csv,text/csv"
          className="campo file:mr-3 file:border-0 file:bg-transparent file:text-white"
          onChange={(event) => setFile(event.target.files?.[0] ?? null)}
        />
      </Campo>
      <AvisoError mensaje={error} />
      <div>
        <Boton type="submit" variante="principal" disabled={!file || pending}>
          {pending ? 'Subiendo...' : 'Subir CSV'}
        </Boton>
      </div>
    </form>
  )
}
