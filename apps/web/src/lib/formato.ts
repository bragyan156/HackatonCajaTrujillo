const soles = new Intl.NumberFormat('es-PE', {
  style: 'currency',
  currency: 'PEN',
  maximumFractionDigits: 0,
})

const solesExactos = new Intl.NumberFormat('es-PE', {
  style: 'currency',
  currency: 'PEN',
  minimumFractionDigits: 2,
})

const entero = new Intl.NumberFormat('es-PE', { maximumFractionDigits: 0 })

export function formatearSoles(valor: number, exacto = false) {
  return exacto ? solesExactos.format(valor) : soles.format(valor)
}

export function formatearEntero(valor: number) {
  return entero.format(valor)
}

export function formatearPorcentaje(valor: number, decimales = 0) {
  return `${(valor * 100).toFixed(decimales)} %`
}

export function formatearFecha(iso: string) {
  return new Date(`${iso}T00:00:00`).toLocaleDateString('es-PE', {
    day: 'numeric',
    month: 'long',
    year: 'numeric',
  })
}

export function formatearFechaCorta(iso: string) {
  return new Date(`${iso}T00:00:00`).toLocaleDateString('es-PE', {
    day: '2-digit',
    month: 'short',
  })
}
