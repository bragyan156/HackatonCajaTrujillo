const formatters = new Map<string, Intl.NumberFormat>()

/** Formats an amount in its currency, for example `S/ 120.50` for PEN. */
export function formatMoney(value: number, currency = 'PEN'): string {
  let formatter = formatters.get(currency)
  if (!formatter) {
    formatter = new Intl.NumberFormat('es-PE', {
      style: 'currency',
      currency,
      minimumFractionDigits: 2,
      maximumFractionDigits: 2,
    })
    formatters.set(currency, formatter)
  }
  return formatter.format(value)
}
