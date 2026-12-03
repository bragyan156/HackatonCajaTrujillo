import type { JobStatus, JobType } from '@/features/job/types'

/** Spanish labels for the technical job statuses and types shown in the UI. */
export const ESTADOS_TAREA: Record<JobStatus, string> = {
  queued: 'En cola',
  running: 'En curso',
  succeeded: 'Completado',
  failed: 'Fallido',
}

export const TIPOS_TAREA: Record<JobType, string> = {
  extraction: 'Extracción',
  cleaning: 'Limpieza',
  training: 'Entrenamiento',
  batch_inference: 'Inferencia por lotes',
  image_extraction: 'Extracción de imágenes',
}

export const MENSAJE_SOLO_LECTURA =
  'Tu perfil es de solo lectura: puedes consultar, pero no crear ni modificar.'
