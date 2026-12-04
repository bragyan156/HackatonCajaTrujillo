import type { ClienteCartera, NivelRiesgo, SeveridadEscenario } from './api/types'

/** Simulación determinista para prototipado. No ejecuta LightGBM ni SHAP. */
export function riesgoDemo(cliente: ClienteCartera, severidad: SeveridadEscenario): ClienteCartera {
  if (severidad === 'fuerte') return { ...cliente }
  const factor = severidad === 'moderado' ? 0.72 : 0.4
  const prob = Math.round(cliente.probAtraso30 * factor * 100) / 100
  const nivel: NivelRiesgo = prob >= 0.7 ? 'critico' : prob >= 0.5 ? 'vulnerable' : prob >= 0.2 ? 'expuesto' : 'bajo'
  return {
    ...cliente,
    probAtraso30: prob,
    nivelRiesgo: nivel,
    perdidaProxy: Math.round(cliente.saldoCapital * prob * 0.6),
    caidaIngresosEstimada: Math.round(cliente.caidaIngresosEstimada * factor * 100) / 100,
  }
}
