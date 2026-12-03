import { useRef, useState, type ReactNode } from 'react'
import { CARTERA } from '@/lib/mock/cartera'
import { useSesion } from './sesion'
import type { CasoLocal, CasosLocales, EvidenciaLocal } from '@/lib/gestion'
import { casoDe, ESTADOS } from '@/lib/gestion'
import type { EstadoGestion } from '@/lib/api/types'
import { ContextoOperaciones } from './operaciones-contexto'

const CLAVE = 'cauce.gestiones.v1'

function iniciales(): CasosLocales {
  const base: CasosLocales = Object.fromEntries(CARTERA.map((c) => [c.clienteId, { estado: c.estadoGestion, historial: [], evidencias: [] }]))
  try {
    const guardados = JSON.parse(localStorage.getItem(CLAVE) ?? '{}') as CasosLocales
    for (const id of Object.keys(base)) {
      const caso = guardados[id]
      if (caso && caso.estado in ESTADOS && Array.isArray(caso.historial) && Array.isArray(caso.evidencias)) {
        base[id] = caso
      }
    }
  } catch { /* Empezar con la muestra si el almacenamiento no está disponible. */ }
  return base
}

export function ProveedorOperaciones({ children }: { children: ReactNode }) {
  const { perfil } = useSesion()
  const [casos, setCasos] = useState<CasosLocales>(iniciales)
  const actual = useRef(casos)

  function guardar(id: string, caso: CasoLocal) {
    const siguiente = { ...actual.current, [id]: caso }
    try { localStorage.setItem(CLAVE, JSON.stringify(siguiente)) }
    catch { throw new Error('No hay espacio para guardar. Usa un archivo más pequeño.') }
    actual.current = siguiente
    setCasos(siguiente)
  }

  function comprobar(id: string) {
    const cliente = CARTERA.find((c) => c.clienteId === id)
    if (!cliente || (perfil.id === 'asesor' && cliente.asesor !== perfil.nombre)) throw new Error('Este cliente no está en tu cartera.')
    return casoDe(actual.current, id)
  }

  function evento(accion: string, detalle: string) {
    return { id: crypto.randomUUID(), fecha: new Date().toISOString(), responsable: perfil.nombre, accion, detalle }
  }

  function registrar(id: string, accion: string, detalle: string, estado: EstadoGestion, extras: Partial<Pick<CasoLocal, 'alternativa' | 'proximaRevision'>> = {}) {
    const caso = comprobar(id)
    if (!detalle.trim()) throw new Error('Registra una observación para continuar.')
    guardar(id, { ...caso, ...extras, estado, historial: [...caso.historial, evento(accion, detalle.trim())] })
  }

  async function adjuntar(id: string, archivo: File) {
    comprobar(id)
    if (!['image/jpeg', 'image/png', 'application/pdf'].includes(archivo.type)) throw new Error('Usa una imagen JPG, PNG o un PDF.')
    if (archivo.size > 1_500_000) throw new Error('El archivo debe pesar menos de 1,5 MB.')
    const contenido = await new Promise<string>((resolve, reject) => {
      const lector = new FileReader()
      lector.onload = () => resolve(String(lector.result))
      lector.onerror = () => reject(new Error('No pudimos leer el archivo.'))
      lector.readAsDataURL(archivo)
    })
    const caso = comprobar(id)
    const evidencia: EvidenciaLocal = { id: crypto.randomUUID(), nombre: archivo.name, tipo: archivo.type, contenido, fecha: new Date().toISOString(), revision: 'pendiente' }
    guardar(id, { ...caso, evidencias: [...caso.evidencias, evidencia], historial: [...caso.historial, evento('Evidencia adjunta', archivo.name)] })
  }

  function revisar(id: string, evidenciaId: string, resultado: EvidenciaLocal['revision']) {
    const caso = comprobar(id)
    const archivo = caso.evidencias.find((e) => e.id === evidenciaId)
    if (!archivo) throw new Error('No encontramos la evidencia.')
    guardar(id, { ...caso, estado: 'en-evaluacion', evidencias: caso.evidencias.map((e) => e.id === evidenciaId ? { ...e, revision: resultado } : e), historial: [...caso.historial, evento('Revisión de evidencia', `${archivo.nombre}: ${resultado}`)] })
  }

  return <ContextoOperaciones.Provider value={{ casos, registrar, adjuntar, revisar }}>{children}</ContextoOperaciones.Provider>
}
