import { useEffect, useRef, useState, type ReactNode } from 'react'
import { CARTERA } from '@/lib/mock/cartera'
import { useSesion } from './sesion'
import type { CasoLocal, CasosLocales, EvidenciaLocal } from '@/lib/gestion'
import { ESTADOS } from '@/lib/gestion'
import type { ClienteCartera, EstadoGestion } from '@/lib/api/types'
import { ContextoOperaciones } from './operaciones-contexto'
import { cauceApi, mapBackendCliente, type BackendCarteraItem } from '@/lib/api/cauce'
import { evidenceApi } from '@/lib/api/evidence'

const CLAVE = 'cauce.gestiones.v1'

function crearCasosIniciales(lista: ClienteCartera[]): CasosLocales {
  const base: CasosLocales = Object.fromEntries(
    lista.map((c) => [c.clienteId, { estado: c.estadoGestion, historial: [], evidencias: [] }]),
  )
  try {
    const guardados = JSON.parse(localStorage.getItem(CLAVE) ?? '{}') as CasosLocales
    for (const id of Object.keys(base)) {
      const caso = guardados[id]
      if (caso && caso.estado in ESTADOS && Array.isArray(caso.historial) && Array.isArray(caso.evidencias)) {
        base[id] = caso
      }
    }
  } catch {
    /* Empezar con la muestra si el almacenamiento no está disponible. */
  }
  return base
}

export function ProveedorOperaciones({ children }: { children: ReactNode }) {
  const { perfil, user } = useSesion()
  const [carteraBase, setCarteraBase] = useState<ClienteCartera[]>(CARTERA)
  const [backendMeta, setBackendMeta] = useState<Record<string, BackendCarteraItem>>({})
  const [cargandoCartera, setCargandoCartera] = useState(true)
  const [casos, setCasos] = useState<CasosLocales>(() => crearCasosIniciales(CARTERA))
  const actual = useRef(casos)

  useEffect(() => {
    actual.current = casos
  }, [casos])

  useEffect(() => {
    if (!user) return
    let active = true
    setCargandoCartera(true)
    Promise.all([cauceApi.listCartera(), cauceApi.listIntervenciones()])
      .then(([items, intervenciones]) => {
        if (!active || items.length === 0) return
        const mapped = items.map(mapBackendCliente)
        const meta: Record<string, BackendCarteraItem> = {}
        for (const item of items) {
          meta[item.cliente_id] = item
        }
        const nextCasos = crearCasosIniciales(mapped)
        for (const inv of intervenciones) {
          if (nextCasos[inv.cliente_id]) {
            nextCasos[inv.cliente_id].historial.push({
              id: inv.intervencion_id,
              fecha: inv.fecha_alerta,
              responsable: inv.asesor_nombre || 'Asesor CAUCE',
              accion: inv.tipo_accion.replace('_', ' '),
              detalle: inv.observaciones || `Nivel ${inv.nivel_riesgo_asignado} · ${inv.resultado}`,
            })
          }
        }
        setCarteraBase(mapped)
        setBackendMeta(meta)
        actual.current = nextCasos
        setCasos(nextCasos)
      })
      .catch(() => {
        /* Si el backend no responde, conserva la muestra local sin bloquear la UI. */
      })
      .finally(() => {
        if (active) setCargandoCartera(false)
      })
    return () => {
      active = false
    }
  }, [user])

  function guardar(id: string, caso: CasoLocal) {
    const siguiente = { ...actual.current, [id]: caso }
    try {
      localStorage.setItem(CLAVE, JSON.stringify(siguiente))
    } catch {
      /* Ignorar si el navegador limita localStorage */
    }
    actual.current = siguiente
    setCasos(siguiente)
  }

  function comprobar(id: string) {
    const cliente = carteraBase.find((c) => c.clienteId === id)
    if (!cliente || (perfil.id === 'asesor' && cliente.asesor !== perfil.nombre)) {
      throw new Error('Este cliente no está en tu cartera.')
    }
    return actual.current[id] ?? { estado: cliente.estadoGestion, historial: [], evidencias: [] }
  }

  function evento(accion: string, detalle: string) {
    return {
      id: crypto.randomUUID(),
      fecha: new Date().toISOString(),
      responsable: user?.email || perfil.nombre,
      accion,
      detalle,
    }
  }

  function registrar(
    id: string,
    accion: string,
    detalle: string,
    estado: EstadoGestion,
    extras: Partial<Pick<CasoLocal, 'alternativa' | 'proximaRevision'>> = {},
  ) {
    const caso = comprobar(id)
    if (!detalle.trim()) throw new Error('Registra una observación para continuar.')
    guardar(id, { ...caso, ...extras, estado, historial: [...caso.historial, evento(accion, detalle.trim())] })

    const meta = backendMeta[id]
    if (meta) {
      const tipoAccion =
        estado === 'intervencion-registrada'
          ? 'reprogramacion'
          : estado === 'en-evaluacion'
            ? 'visita'
            : 'contacto_preventivo'
      void cauceApi
        .createIntervencion({
          cliente_id: meta.cliente_id,
          credito_id: meta.credito_id,
          asesor_id: meta.asesor_id,
          nivel_riesgo_asignado: meta.nivel_riesgo,
          nivel_verificacion: estado === 'en-evaluacion' ? 2 : 1,
          tipo_accion: tipoAccion,
          compromiso_pago_fecha: extras.proximaRevision || null,
          observaciones: detalle.trim(),
        })
        .catch(() => undefined)
    }
  }

  async function adjuntar(id: string, archivo: File) {
    comprobar(id)
    if (!['image/jpeg', 'image/png', 'application/pdf'].includes(archivo.type)) {
      throw new Error('Usa una imagen JPG, PNG o un PDF.')
    }
    if (archivo.size > 5_000_000) {
      throw new Error('El archivo debe pesar menos de 5 MB.')
    }

    const meta = backendMeta[id]
    if (meta && archivo.type.startsWith('image/')) {
      const { upload_url, storage_path } = await evidenceApi.requestUploadUrl(archivo.name)
      await evidenceApi.uploadToSignedUrl(upload_url, archivo)
      await evidenceApi.createDocumentOcr(storage_path, meta.codigo_cliente, 'Evidencia subida desde CAUCE')
      const caso = comprobar(id)
      guardar(id, {
        ...caso,
        historial: [...caso.historial, evento('Evidencia OCR enviada', archivo.name)],
      })
      return
    }

    const contenido = await new Promise<string>((resolve, reject) => {
      const lector = new FileReader()
      lector.onload = () => resolve(String(lector.result))
      lector.onerror = () => reject(new Error('No pudimos leer el archivo.'))
      lector.readAsDataURL(archivo)
    })
    const caso = comprobar(id)
    const evidencia: EvidenciaLocal = {
      id: crypto.randomUUID(),
      nombre: archivo.name,
      tipo: archivo.type,
      contenido,
      fecha: new Date().toISOString(),
      revision: 'pendiente',
    }
    guardar(id, {
      ...caso,
      evidencias: [...caso.evidencias, evidencia],
      historial: [...caso.historial, evento('Evidencia adjunta', archivo.name)],
    })
  }

  function revisar(id: string, evidenciaId: string, resultado: EvidenciaLocal['revision']) {
    const caso = comprobar(id)
    const archivo = caso.evidencias.find((e) => e.id === evidenciaId)
    if (!archivo) throw new Error('No encontramos la evidencia.')
    guardar(id, {
      ...caso,
      estado: 'en-evaluacion',
      evidencias: caso.evidencias.map((e) => (e.id === evidenciaId ? { ...e, revision: resultado } : e)),
      historial: [...caso.historial, evento('Revisión de evidencia', `${archivo.nombre}: ${resultado}`)],
    })
  }

  return (
    <ContextoOperaciones.Provider
      value={{ carteraBase, backendMeta, cargandoCartera, casos, registrar, adjuntar, revisar }}
    >
      {children}
    </ContextoOperaciones.Provider>
  )
}
