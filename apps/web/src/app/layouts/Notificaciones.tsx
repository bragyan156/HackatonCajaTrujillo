import { Link } from 'react-router'
import {
  ArrowUpRightIcon,
  CloudRainIcon,
  FileTextIcon,
  UsersThreeIcon,
  type Icon,
} from '@phosphor-icons/react'
import { PanelLateral } from '@/components/PanelLateral'
import { useSesion } from '@/app/sesion'
import { useCartera } from '@/app/operaciones-contexto'
import { useEvidenceList } from '@/features/evidence/hooks/use-evidence'
import { isReviewable } from '@/features/evidence/types'
import { VIGILANCIA } from '@/lib/mock/vigilancia'

interface Aviso {
  id: string
  titulo: string
  detalle: string
  to: string
  icono: Icon
  tono: string
}

/** Bandeja de avisos internos: cartera y vigilancia del modelo, más las evidencias por revisar. */
export function Notificaciones({ cerrar }: { cerrar: () => void }) {
  const { perfil, escenario } = useSesion()
  const cartera = useCartera()
  const documentos = useEvidenceList({ kind: 'document' })

  const criticos = cartera.filter((c) => c.nivelRiesgo === 'critico')
  const porCodigo = new Map(cartera.map((cliente) => [cliente.clienteId, cliente]))
  const pendientes = (documentos.data ?? [])
    .filter(isReviewable)
    .map((evidencia) => porCodigo.get(evidencia.client_code))
    .filter((cliente) => cliente !== undefined)
  const vigilancia = VIGILANCIA.filter(
    (v) => v.nivel === 'critico'
      && (perfil.id === 'jefe' || cartera.some((c) => v.zona.includes(c.distrito) || v.zona.includes(c.agencia))),
  ).slice(0, 2)
  const agencia = perfil.id === 'asesor' ? cartera[0]?.agencia : undefined

  const avisos: Aviso[] = [
    ...(criticos.length > 0
      ? [{
          id: 'cartera',
          titulo: `${criticos.length} ${criticos.length === 1 ? 'cliente' : 'clientes'} en riesgo crítico`,
          detalle: 'Revisa la cartera prioritaria y registra el primer contacto.',
          to: `/cartera?riesgo=critico${agencia ? `&agencia=${encodeURIComponent(agencia)}` : ''}`,
          icono: UsersThreeIcon,
          tono: 'bg-critico/10 text-critico',
        }]
      : []),
    ...(pendientes.length > 0
      ? [{
          id: 'evidencias',
          titulo: `${pendientes.length} ${pendientes.length === 1 ? 'evidencia por revisar' : 'evidencias por revisar'}`,
           detalle: `${pendientes[0]!.negocio} espera tu revisión.`,
           to: `/cartera?cliente=${pendientes[0]!.clienteId}&tab=gestion&seccion=evidencias`,
          icono: FileTextIcon,
          tono: 'bg-expuesto/10 text-expuesto',
        }]
      : []),
    ...vigilancia.map((v) => ({
      id: v.id,
      titulo: v.titulo,
      detalle: v.zona,
      to: '/clima#vigilancia',
      icono: CloudRainIcon,
      tono: 'bg-vulnerable/10 text-vulnerable',
    })),
    {
      id: 'escenario',
      titulo: `Escenario ${escenario.nombre}`,
      detalle: `Horizonte de ${escenario.horizonteDias} días. Revisa el impacto en la cartera.`,
      to: '/clima#vigilancia',
      icono: CloudRainIcon,
      tono: 'bg-white/5 text-tinta-2',
    },
  ].slice(0, 5)

  return (
    <PanelLateral
      titulo="Notificaciones"
      subtitulo={`${avisos.length} ${avisos.length === 1 ? 'aviso' : 'avisos'} en tu ámbito`}
      cerrar={cerrar}
    >
      <ul className="space-y-3">
        {avisos.map((aviso) => {
          const Icono = aviso.icono
          return (
            <li key={aviso.id}>
              <Link
                to={aviso.to}
                onClick={cerrar}
                className="group flex items-start gap-3 rounded-superficie border border-divisor bg-superficie p-4 transition-colors hover:border-divisor-alto hover:bg-hover"
              >
                <span className={`flex size-9 shrink-0 items-center justify-center rounded-control ${aviso.tono}`}>
                  <Icono size={18} weight="duotone" aria-hidden />
                </span>
                <span className="min-w-0 flex-1">
                  <span className="block text-dato font-medium text-white">{aviso.titulo}</span>
                  <span className="mt-1 block text-meta text-tinta-2">{aviso.detalle}</span>
                </span>
                <ArrowUpRightIcon size={16} className="mt-1 shrink-0 text-gris group-hover:text-white" aria-hidden />
              </Link>
            </li>
          )
        })}
      </ul>
      <p className="mt-6 border-t border-divisor pt-4 text-meta leading-relaxed text-gris">
        Los avisos combinan la cartera y la vigilancia del modelo con las evidencias guardadas en el servidor. No son alertas oficiales ni mensajes enviados al cliente.
      </p>
    </PanelLateral>
  )
}
