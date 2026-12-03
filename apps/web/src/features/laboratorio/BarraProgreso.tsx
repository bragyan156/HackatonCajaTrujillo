/** Accessible progress bar (0-100). */
export function BarraProgreso({ valor, etiqueta }: { valor: number; etiqueta: string }) {
  const v = Math.max(0, Math.min(100, valor))
  return (
    <div
      role="progressbar"
      aria-label={etiqueta}
      aria-valuemin={0}
      aria-valuemax={100}
      aria-valuenow={v}
      className="h-2 w-full overflow-hidden rounded-full bg-hover"
    >
      <div className="h-full bg-rojo transition-[width] duration-300 motion-reduce:transition-none" style={{ width: `${v}%` }} />
    </div>
  )
}
