import { Link } from 'react-router'
import { CaretRightIcon as ChevronRight, PhoneIcon as Phone, TruckIcon as Truck, WavesIcon as Waves } from '@phosphor-icons/react'
import { Semaforo } from '@/components/Semaforo'
import { formatearPorcentaje, formatearSoles } from '@/lib/formato'
import type { ClienteCartera } from '@/lib/api/types'

const ACTIVIDADES: Record<string, string> = {
  comercio: 'Comercio',
  agricultura: 'Agricultura',
  ganaderia: 'Ganadería',
  transporte: 'Transporte',
  restaurante: 'Restaurante',
  manufactura: 'Manufactura',
  servicios: 'Servicios',
}

const ACCIONES: Record<string, string> = {
  pendiente: 'Llamar hoy',
  asignado: 'Llamar hoy',
  contactado: 'Pedir evidencia',
  'esperando-evidencia': 'Esperando al cliente',
  'en-evaluacion': 'Evaluar alternativa',
  'intervencion-registrada': 'Hacer seguimiento',
  seguimiento: 'Revisar compromiso',
  cerrado: 'Sin acción',
}

export function ListaClientes({ clientes }: { clientes: ClienteCartera[] }) {
  return (
    <ul className="divide-y divide-divisor border-t border-divisor">
      {clientes.map((c) => (
        <li key={c.clienteId}>
          <Link
            to={`/cartera/${c.clienteId}`}
            className="group flex items-start gap-4 py-4 transition-colors hover:bg-hover"
          >
            <div className="min-w-0 flex-1">
              <div className="flex flex-wrap items-center gap-x-3 gap-y-1">
                <p className="truncate text-cuerpo font-medium text-tinta">{c.negocio}</p>
                <Semaforo nivel={c.nivelRiesgo} soloIcono />
              </div>

              <p className="mt-1 flex flex-wrap items-center gap-x-2 text-meta text-gris">
                <span>{ACTIVIDADES[c.actividad]}</span>
                <span aria-hidden>·</span>
                <span>{c.distrito}</span>
                {c.exposicionDirecta ? (
                  <Waves className="size-3.5 text-vulnerable" aria-label="Zona inundable" />
                ) : null}
                {c.exposicionLogistica ? (
                  <Truck className="size-3.5 text-vulnerable" aria-label="Vía interrumpida" />
                ) : null}
              </p>

              <p className="etiqueta mt-2.5 flex flex-wrap items-center gap-x-3 gap-y-1">
                <span className="flex items-center gap-1.5 text-rojo">
                  <Phone className="size-3" aria-hidden />
                  {ACCIONES[c.estadoGestion]}
                </span>
                <span className="text-gris">
                  {c.diasAtraso > 0
                    ? `${c.diasAtraso} días de atraso`
                    : c.diasAlVencimiento < 0 ? 'al día' : `vence en ${c.diasAlVencimiento} días`}
                </span>
              </p>
            </div>

            <div className="shrink-0 text-right">
              <p className="cifra text-dato text-tinta">{formatearSoles(c.saldoCapital)}</p>
              <p className="text-meta text-gris">{formatearPorcentaje(c.probAtraso30)} de atraso</p>
            </div>

            <ChevronRight
              className="mt-1 size-4 shrink-0 text-divisor-alto transition-colors group-hover:text-tinta"
              aria-hidden
            />
          </Link>
        </li>
      ))}
    </ul>
  )
}
