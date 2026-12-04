import { Navigate, useLocation } from 'react-router-dom'

/** Conserva enlaces antiguos sin mantener una pantalla independiente. */
export function RedirigirGestiones() {
  const { search } = useLocation()
  const anterior = new URLSearchParams(search)
  const nuevos = new URLSearchParams()
  if (anterior.has('agencia')) nuevos.set('agencia', anterior.get('agencia')!)
  if (anterior.has('cliente')) {
    nuevos.set('cliente', anterior.get('cliente')!)
    nuevos.set('tab', 'gestion')
    if (anterior.get('tab') === 'evidencias') nuevos.set('seccion', 'evidencias')
  }
  const filtro = nuevos.toString()
  return <Navigate to={`/cartera${filtro ? `?${filtro}` : ''}`} replace />
}
