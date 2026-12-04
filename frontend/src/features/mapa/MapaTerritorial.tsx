import { Link } from 'react-router-dom'
import { Encabezado, Seccion } from '@/components/Seccion'
import { MapaAgencias } from '@/features/dashboard/MapaAgencias'
import { ClienteMini } from '@/components/ClienteMini'
import { useCartera } from '@/app/operaciones-contexto'
import { useSesion } from '@/app/sesion'

export function MapaTerritorial() {
  const cartera = useCartera()
  const { perfil } = useSesion()
  const expuestos = cartera.filter((c) => c.exposicionDirecta || c.exposicionLogistica)
  return (
    <div className="mx-auto max-w-6xl">
      <Encabezado titulo="Mapa territorial" etiqueta="Zona Norte · agencias y cartera" />
      <MapaAgencias key={perfil.id} ambito={perfil.id === 'asesor' ? cartera[0]?.agencia : undefined} />
      <Seccion titulo="Negocios con exposición" acciones={<Link to="/cartera" className="text-dato text-tinta-2 hover:text-white">Ver cartera</Link>}>
        <div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-3">{expuestos.map((c) => <ClienteMini key={c.clienteId} cliente={c} />)}</div>
      </Seccion>
    </div>
  )
}
