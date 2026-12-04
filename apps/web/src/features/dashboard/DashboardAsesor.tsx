import { useNavigate } from 'react-router'
import { FileTextIcon as FileCheck } from '@phosphor-icons/react'
import { Boton } from '@/components/Boton'
import { Cifra } from '@/components/Cifra'
import { Encabezado, Seccion } from '@/components/Seccion'
import { ClientesPorRiesgo } from './ClientesPorRiesgo'
import { ResumenClientesAsesor } from './ResumenClientesAsesor'
import { useSesion } from '@/app/sesion'
import { useCartera } from '@/app/operaciones-contexto'
import { ASESORES } from '@/lib/mock/equipo'
import { formatearFecha, formatearSoles } from '@/lib/formato'
import { useEvidenceList } from '@/features/evidence/hooks/use-evidence'
import { isReviewable } from '@/features/evidence/types'

export function DashboardAsesor() {
  const { perfil, escenario } = useSesion()
  const navegar = useNavigate()

  const carteraPropia = useCartera()
  const asesor = ASESORES.find((a) => a.nombre === perfil.nombre)
  const hoy = carteraPropia.filter((c) => c.estadoGestion !== 'cerrado')
    .sort((a, b) => b.perdidaProxy - a.perdidaProxy)
    .slice(0, 5)

  // Real documents waiting for review (or typed by hand after a failed read) in this advisor's portfolio.
  const documentos = useEvidenceList({ kind: 'document' })
  const propios = new Set(carteraPropia.map((c) => c.clienteId))
  const porRevisar = (documentos.data ?? []).filter((e) => isReviewable(e) && propios.has(e.client_code))
  const evidencias = porRevisar.length
  const saldoEnRiesgo = hoy.reduce((s, c) => s + c.saldoCapital, 0)
  return (
    <div className="mx-auto max-w-4xl">
      <Encabezado
        etiqueta={`${perfil.ambito} · ${formatearFecha(escenario.fechaCorte)}`}
        titulo="Tu trabajo de hoy"
        acciones={
          <Boton variante="principal" tamano="compacto" onClick={() => navegar(hoy[0] ? `/cartera?cliente=${hoy[0].clienteId}&tab=gestion` : '/cartera')}>
            Registrar contacto
          </Boton>
        }
      />

      <div className="grid gap-10 border-t-2 border-divisor-alto pt-8 sm:grid-cols-3">
        <Cifra etiqueta="Por atender" valor={hoy.length} destacada />
        <Cifra etiqueta="Saldo en juego" valor={formatearSoles(saldoEnRiesgo)} />
        <Cifra
          etiqueta="Evidencias por revisar"
          valor={evidencias}
          acento={evidencias > 0}
        />
      </div>

      <div className="h-12" />

      <Seccion titulo="Mis clientes">
        {asesor ? <ResumenClientesAsesor clientes={carteraPropia} /> : null}
        <ClientesPorRiesgo clientes={carteraPropia} rutaCliente={(c) => `/cartera?cliente=${c.clienteId}`} />
      </Seccion>

      {evidencias > 0 ? (
        <Seccion titulo="Evidencias recibidas">
          <div className="flex items-center gap-4 border border-divisor-alto bg-superficie px-5 py-5">
            <FileCheck className="size-5 shrink-0 text-rojo" weight="duotone" aria-hidden />
            <p className="min-w-0 flex-1 text-dato text-tinta-2">
              {evidencias === 1 ? '1 documento por revisar' : `${evidencias} documentos por revisar`}
            </p>
            <Boton variante="principal" tamano="compacto" onClick={() => navegar(`/cartera?cliente=${porRevisar[0]!.client_code}&tab=gestion&seccion=evidencias`)}>
              Revisar
            </Boton>
          </div>
        </Seccion>
      ) : null}

    </div>
  )
}
