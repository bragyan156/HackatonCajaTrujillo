export type Peligro = 'lluvias' | 'inundacion' | 'viento'
export type Horizonte = 7 | 15 | 30
export type Confianza = 'alta' | 'media' | 'baja'

export const PELIGROS: { id: Peligro; etiqueta: string; detalle: string }[] = [
  { id: 'lluvias', etiqueta: 'Lluvias intensas', detalle: 'Acumulados de precipitación y suelos saturados' },
  { id: 'inundacion', etiqueta: 'Inundación y desborde', detalle: 'Ríos, drenaje y zonas bajas' },
  { id: 'viento', etiqueta: 'Viento costero', detalle: 'Ráfagas y afectación de operaciones' },
]

export const HORIZONTES: { dias: Horizonte; etiqueta: string }[] = [
  { dias: 7, etiqueta: '7 días' },
  { dias: 15, etiqueta: '15 días' },
  { dias: 30, etiqueta: '30 días' },
]

/** What the monitor shows per agency: the model's forecast plus the exposure of its portfolio. */
export interface Prediccion {
  probabilidad: number
  clientes: number
  saldo: number
  ventana: string
  confianza: Confianza
  senales: string[]
  serie: { dia: number; valor: number }[]
}
