import { Encabezado } from '@/components/Seccion'
import { MapaAgencias } from './MapaAgencias'
import { IndicadoresCartera } from './IndicadoresCartera'
import { EquipoAsesores } from './EquipoAsesores'
import { useSesion } from '@/app/sesion'
import { formatearFecha } from '@/lib/formato'
import { useState } from 'react'
import { Selector } from '@/components/Selector'
import type { AgenciaResumen } from '@/lib/mock/zona'
import { CORTE_INICIAL, OPCIONES_CORTE, obtenerCorteCartera } from '@/lib/mock/cortes-cartera'

export function DashboardJefe() {
  const { perfil } = useSesion()
  const [corteId, setCorteId] = useState(CORTE_INICIAL)
  const corte = obtenerCorteCartera(corteId)
  const [agencia, setAgencia] = useState<AgenciaResumen>()

  return (
    <div className="mx-auto max-w-6xl">
      <div className="mb-8 grid gap-5 md:grid-cols-[minmax(0,1fr)_288px] md:items-center">
        <div className="[&>header]:pb-0">
          <Encabezado
            etiqueta={`${perfil.ambito} · corte al ${formatearFecha(corte.fechaCorte)}`}
            titulo="Estado general de la cartera"
          />
        </div>
        <Selector
          etiqueta="Mes de corte"
          valor={corteId}
          cambiar={setCorteId}
          opciones={OPCIONES_CORTE}
        />
      </div>
      <IndicadoresCartera corteId={corteId} />
      <MapaAgencias alSeleccionar={setAgencia} />
      <EquipoAsesores agencia={agencia?.nombre} />
    </div>
  )
}
