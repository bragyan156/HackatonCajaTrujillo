import type { EstadoGestion as Estado } from '@/lib/api/types'
import { ESTADOS } from '@/lib/gestion'

export function EstadoGestion({ estado }: { estado: Estado }) {
  return <span className={`inline-flex rounded-full px-2.5 py-1 text-meta ${estado === 'cerrado' ? 'bg-bajo/10 text-bajo' : estado === 'pendiente' ? 'bg-vulnerable/10 text-vulnerable' : 'bg-white/5 text-tinta-2'}`}>{ESTADOS[estado]}</span>
}
