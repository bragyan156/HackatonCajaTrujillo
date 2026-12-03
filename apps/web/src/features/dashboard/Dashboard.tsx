import { useSesion } from '@/app/sesion'
import { DashboardJefe } from './DashboardJefe'
import { DashboardAsesor } from './DashboardAsesor'

/** Dos vistas distintas: el jefe decide, el asesor ejecuta. */
export function Dashboard() {
  const { perfil } = useSesion()
  return perfil.id === 'jefe' ? <DashboardJefe /> : <DashboardAsesor />
}
