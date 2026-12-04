import { UploadSimpleIcon } from '@phosphor-icons/react'
import { useState, type FormEvent } from 'react'
import { Boton } from '@/components/Boton'
import { useUploadEvidence } from '../hooks/use-evidence'
import { type EvidenceKind, IMAGE_ACCEPT, MAX_IMAGE_BYTES } from '../types'

const TIPOS_IMAGEN = ['image/jpeg', 'image/png', 'image/webp']

/** Validates the chosen file; returns the message to show, or an empty string. */
function validarArchivo(file: File | undefined): string {
  if (!file) return 'Elige una imagen'
  if (!TIPOS_IMAGEN.includes(file.type)) return 'Solo imágenes JPEG, PNG o WebP'
  if (file.size > MAX_IMAGE_BYTES) return 'La imagen debe pesar 10 MB o menos'
  return ''
}

/** Uploads a photo (visual evidence) or a document (its data is read by OCR) for a client. */
export function SubirEvidencia({ clientCode }: { clientCode: string }) {
  const subir = useUploadEvidence()
  const [kind, setKind] = useState<EvidenceKind>('photo')
  const [description, setDescription] = useState('')
  const [file, setFile] = useState<File | undefined>()
  const [inputKey, setInputKey] = useState(0)
  const [errorArchivo, setErrorArchivo] = useState('')
  const [mensaje, setMensaje] = useState('')
  const [error, setError] = useState('')

  async function enviar(e: FormEvent) {
    e.preventDefault()
    setMensaje('')
    setError('')
    const problema = validarArchivo(file)
    setErrorArchivo(problema)
    if (problema || !file) return
    try {
      await subir.mutateAsync({ kind, file, client_code: clientCode, description: description.trim() || undefined })
      setMensaje(kind === 'photo' ? 'Foto guardada.' : 'Documento enviado: estamos leyendo sus datos.')
      setDescription('')
      setFile(undefined)
      setInputKey((k) => k + 1)
    } catch (err) { setError(err instanceof Error ? err.message : 'No pudimos subir la imagen.') }
  }

  return (
    <form onSubmit={enviar} noValidate className="mb-8 space-y-4 rounded-superficie border border-dashed border-divisor-alto p-5">
      <div className="grid gap-4 sm:grid-cols-2">
        <label className="block text-meta text-tinta-2">Tipo de evidencia
          <select className="campo mt-2" value={kind} onChange={(e) => setKind(e.target.value as EvidenceKind)}>
            <option value="photo">Foto del negocio</option>
            <option value="document">Documento con datos (se leen automáticamente)</option>
          </select>
        </label>
        <label className="block text-meta text-tinta-2">Descripción (opcional)
          <input className="campo mt-2" maxLength={1000} value={description} onChange={(e) => setDescription(e.target.value)} />
        </label>
      </div>
      <div>
        <label htmlFor="evidencia-imagen" className="block text-meta text-tinta-2">Imagen</label>
        <input id="evidencia-imagen" key={inputKey} type="file" accept={IMAGE_ACCEPT} className="campo mt-2" aria-invalid={Boolean(errorArchivo)} aria-describedby="evidencia-imagen-ayuda" onChange={(e) => { const elegido = e.target.files?.[0]; const problema = elegido ? validarArchivo(elegido) : ''; setFile(problema ? undefined : elegido); setErrorArchivo(problema) }} />
        <span id="evidencia-imagen-ayuda" className="mt-1 block text-meta text-gris">JPEG, PNG o WebP · hasta 10 MB</span>
        {errorArchivo ? <span className="mt-1 block text-meta text-critico">{errorArchivo}</span> : null}
      </div>
      <Boton type="submit" variante="principal" disabled={subir.isPending}>
        <UploadSimpleIcon size={16} aria-hidden />{subir.isPending ? 'Subiendo…' : kind === 'photo' ? 'Subir foto' : 'Subir y leer datos'}
      </Boton>
      {mensaje ? <p role="status" className="text-dato text-bajo">{mensaje}</p> : null}
      {error ? <p role="alert" className="text-dato text-critico">{error}</p> : null}
    </form>
  )
}
