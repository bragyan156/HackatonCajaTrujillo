import { Link, useNavigate } from 'react-router'
import { ArrowRightIcon as ArrowRight, FileTextIcon as FileCheck, MapPinIcon as MapPin } from '@phosphor-icons/react'
import { Boton } from '@/components/Boton'
import { Cifra } from '@/components/Cifra'
import { Encabezado, Seccion } from '@/components/Seccion'
import { ListaClientes } from './ListaClientes'
import { useSesion } from '@/app/sesion'
import { useCartera } from '@/app/operaciones-contexto'
import { formatearFecha, formatearSoles } from '@/lib/formato'
import { useEvidenceList } from '@/features/evidence/hooks/use-evidence'
import { isReviewable } from '@/features/evidence/types'

export function DashboardAsesor() {
  const { perfil, escenario } = useSesion()
  const navegar = useNavigate()

  const carteraPropia = useCartera()
  const hoy = carteraPropia.filter((c) => c.estadoGestion !== 'cerrado')
    .sort((a, b) => b.perdidaProxy - a.perdidaProxy)
    .slice(0, 5)

  // Real documents waiting for review (or typed by hand after a failed read) in this advisor's portfolio.
  const documentos = useEvidenceList({ kind: 'document' })
  const propios = new Set(carteraPropia.map((c) => c.clienteId))
  const porRevisar = (documentos.data ?? []).filter((e) => isReviewable(e) && propios.has(e.client_code))
  const evidencias = porRevisar.length
  const saldoEnRiesgo = hoy.reduce((s, c) => s + c.saldoCapital, 0)
  const candidatosVisita = hoy.filter((c) => c.nivelRiesgo === 'critico')
  const visitas = [...new Set(candidatosVisita.map((c) => c.distrito))].map((zona) => {
    const grupo = candidatosVisita.filter((c) => c.distrito === zona)
    return { zona, clientes: grupo.length, saldo: grupo.reduce((s, c) => s + c.saldoCapital, 0), clienteId: grupo[0]!.clienteId }
  })

  return (
    <div className="mx-auto max-w-4xl">
      <Encabezado
        etiqueta={`${perfil.ambito} · ${formatearFecha(escenario.fechaCorte)}`}
        titulo="Tu trabajo de hoy"
        acciones={
          <Boton variante="principal" tamano="compacto" onClick={() => navegar('/gestiones')}>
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

      <Seccion
        titulo="Atender primero"
        acciones={
          <Link
            to="/gestiones"
            className="etiqueta flex items-center gap-1.5 text-gris transition-colors hover:text-tinta"
          >
            Todas
            <ArrowRight className="size-3.5" aria-hidden />
          </Link>
        }
      >
        <ListaClientes clientes={hoy} />
      </Seccion>

      <Seccion
        titulo="Visitas por evaluar"
      >
        <ul className="divide-y divide-divisor border-t border-divisor">
          {visitas.map((v) => (
            <li key={v.zona} className="flex flex-wrap items-center gap-4 py-4">
              <MapPin className="size-4 shrink-0 text-gris" weight="duotone" aria-hidden />
              <div className="min-w-0 flex-1">
                <p className="text-cuerpo text-tinta">{v.zona}</p>
                <p className="etiqueta mt-1 text-gris">{v.clientes} clientes</p>
              </div>
              <p className="cifra shrink-0 text-dato text-tinta">{formatearSoles(v.saldo)}</p>
              <Boton variante="secundario" tamano="compacto" onClick={() => navegar(`/gestiones?cliente=${v.clienteId}`)}>
                Ver caso
              </Boton>
            </li>
          ))}
        </ul>
        {visitas.length === 0 ? <p className="text-dato text-gris">Sin visitas prioritarias bajo este escenario.</p> : null}
      </Seccion>

      {evidencias > 0 ? (
        <Seccion titulo="Evidencias recibidas">
          <div className="flex items-center gap-4 border border-divisor-alto bg-superficie px-5 py-5">
            <FileCheck className="size-5 shrink-0 text-rojo" weight="duotone" aria-hidden />
            <p className="min-w-0 flex-1 text-dato text-tinta-2">
              {evidencias === 1 ? '1 documento por revisar' : `${evidencias} documentos por revisar`}
            </p>
            <Boton variante="principal" tamano="compacto" onClick={() => navegar(`/gestiones?cliente=${porRevisar[0]!.client_code}&tab=evidencias`)}>
              Revisar
            </Boton>
          </div>
        </Seccion>
      ) : null}

    </div>
  )
}
