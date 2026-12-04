/**
 * Loads the API portfolio (synthetic clients + the model's forecast) into the data modules the
 * screens read (`lib/mock/*`). Those modules keep sample data only for tests and as fallback.
 */
import type {
  Actividad,
  ClienteCartera,
  Escenario,
  NivelRiesgo,
  PerfilId,
  Perfil,
} from '@/lib/api/types'
import { establecerCartera } from '@/lib/mock/cartera'
import { establecerCortes, type CorteCartera } from '@/lib/mock/cortes-cartera'
import { establecerAsesores, type AsesorResumen } from '@/lib/mock/equipo'
import { establecerIndicadores } from '@/lib/mock/indicadores'
import { establecerPerfiles, PERFILES } from '@/lib/mock/perfiles'
import type { EscenarioVigilancia } from '@/lib/mock/vigilancia'
import { establecerVigilancia } from '@/lib/mock/vigilancia'
import { establecerZona, type AgenciaResumen } from '@/lib/mock/zona'
import type { PortfolioClient, PortfolioData, PortfolioMonitor, Workspace } from './types'

/** Assumption: contacts one advisor can make in a week. No capacity data is recorded yet. */
export const CAPACIDAD_SEMANAL_POR_ASESOR = 12
/** Assumption: share of the expected loss that remains after an intervention. */
export const PERDIDA_RESTANTE_CON_INTERVENCION = 0.8

const MESES = ['Ene', 'Feb', 'Mar', 'Abr', 'May', 'Jun', 'Jul', 'Ago', 'Sep', 'Oct', 'Nov', 'Dic']
const MESES_LARGOS = [
  'Enero',
  'Febrero',
  'Marzo',
  'Abril',
  'Mayo',
  'Junio',
  'Julio',
  'Agosto',
  'Septiembre',
  'Octubre',
  'Noviembre',
  'Diciembre',
]
const NIVELES: NivelRiesgo[] = ['critico', 'vulnerable', 'expuesto', 'bajo']
const EN_ALERTA = new Set(['critico', 'alto'])

function conteo(n: Record<string, number>): Record<NivelRiesgo, number> {
  return {
    critico: n.critico ?? 0,
    vulnerable: n.vulnerable ?? 0,
    expuesto: n.expuesto ?? 0,
    bajo: n.bajo ?? 0,
  }
}

export function titulo(texto: string) {
  return texto.toLowerCase().replace(/(^|\s)\S/g, (l) => l.toUpperCase())
}

function mes(periodo: string, largo = false) {
  const [anio, numero] = periodo.split('-')
  const nombre = (largo ? MESES_LARGOS : MESES)[Number(numero) - 1] ?? numero
  return largo ? `${nombre} ${anio}` : nombre!
}

export function etiquetaMes(periodo: string) {
  return mes(periodo, true).toLowerCase()
}

function actividadDe(rubro: string): Actividad {
  const r = rubro.toLowerCase()
  if (/arroz|cultivo|hortaliza|agr|fruta|caña|maíz/.test(r)) return 'agricultura'
  if (/ganad|avícola|aves|crianza|lecher/.test(r)) return 'ganaderia'
  if (/transporte|mototaxi|carga/.test(r)) return 'transporte'
  if (/restaurante|comida|pollería|menú/.test(r)) return 'restaurante'
  if (/textil|confecci|carpinter|panader|manufact|metal/.test(r)) return 'manufactura'
  if (/bodega|abarrote|comercio|venta|mercado|tienda/.test(r)) return 'comercio'
  return 'servicios'
}

function cliente(
  c: PortfolioClient,
  agencias: Map<string, string>,
  asesores: Map<string, string>,
): ClienteCartera {
  return {
    clienteId: c.cliente_id,
    negocio: c.nombre,
    actividad: actividadDe(c.rubro),
    segmento: c.tipo_credito.includes('consumo')
      ? 'consumo'
      : c.tipo_credito.includes('pequena')
        ? 'pequena-empresa'
        : 'microempresa',
    distrito: titulo(c.distrito),
    provincia: titulo(c.provincia),
    agencia: agencias.get(c.agencia_id) ?? c.agencia_id,
    asesor: asesores.get(c.asesor_id) ?? c.asesor_id,
    saldoCapital: c.saldo_capital,
    cuota: c.cuota_mensual,
    diasAlVencimiento: -1,
    diasAtraso: c.dias_atraso,
    nivelRiesgo: c.nivel_riesgo,
    probAtraso30: c.prob_deterioro,
    perdidaProxy: Math.max(0, c.gasto_provisiones_esperado),
    caidaIngresosEstimada: c.prob_clima,
    exposicionDirecta: EN_ALERTA.has(c.estado_climatico),
    exposicionLogistica: false,
    estadoGestion:
      c.nivel_riesgo === 'critico'
        ? 'pendiente'
        : c.nivel_riesgo === 'vulnerable'
          ? 'asignado'
          : 'seguimiento',
    rubro: c.rubro,
    categoria: c.categoria,
    categoriaEsperada: c.categoria_esperada,
    estadoClimatico: c.estado_climatico,
  }
}

function vigilancia(monitor: PortfolioMonitor): EscenarioVigilancia[] {
  return monitor.alerts.map((a, i) => ({
    id: `ALERTA-${i + 1}`,
    evento: 'Lluvias',
    titulo: `Lluvias: ${Math.round(a.prob_max * 100)} % de probabilidad de emergencia en ${a.distrito}`,
    zona: `${a.distrito} · ${a.provincia}`,
    tipo: 'clima',
    nivel: a.estado === 'critico' ? ('critico' as const) : ('vulnerable' as const),
    fecha: `${a.mes_pico}-01`,
    escenario: 'modelo',
    probabilidad: a.prob_max,
    clientes: a.clientes,
    mesPico: a.mes_pico,
    detalle: `El modelo de lluvias marca estado ${a.estado} con pico en ${etiquetaMes(a.mes_pico)}. ${a.clientes} clientes de ${a.agencia} tienen su negocio en el distrito.`,
  }))
}

/** The model run the screens show: its last data month, window and the zone it covers. */
export function escenarioDe(workspace: Workspace, monitor: PortfolioMonitor): Escenario {
  const [anio, numero] = workspace.data_until.split('-').map(Number)
  const ultimoDia = new Date(Date.UTC(anio!, numero!, 0)).toISOString().slice(0, 10)
  const dias = monitor.meses * 30
  return {
    id: `modelo-${workspace.data_until}`,
    nombre: `Pronóstico de lluvias del modelo, datos a ${etiquetaMes(workspace.data_until)}`,
    severidad: 'fuerte',
    fechaCorte: ultimoDia,
    horizonteDias: (dias <= 30 ? 30 : dias <= 60 ? 60 : 90) as Escenario['horizonteDias'],
    cobertura: [...new Set(workspace.agencies.map((a) => titulo(a.departamento)))],
    estado: 'activo',
  }
}

export function cargarPortafolio({ workspace, clients, trend, monitor }: PortfolioData) {
  const nombresAgencia = new Map(workspace.agencies.map((a) => [a.agencia_id, a.nombre]))
  const nombresAsesor = new Map(workspace.advisors.map((a) => [a.asesor_id, a.nombre]))
  const cartera = clients.map((c) => cliente(c, nombresAgencia, nombresAsesor))

  const p = workspace.profile
  const perfil: Perfil = {
    id: p.perfil as PerfilId,
    nombre: p.nombre,
    cargo: p.cargo,
    ambito: p.ambito,
    tipo: 'interno',
  }
  establecerPerfiles({ ...PERFILES, [perfil.id]: perfil })

  const distribucion = NIVELES.map((nivel) => {
    const grupo = cartera.filter((c) => c.nivelRiesgo === nivel)
    return { nivel, clientes: grupo.length, saldo: grupo.reduce((s, c) => s + c.saldoCapital, 0) }
  })
  const saldo = cartera.reduce((s, c) => s + c.saldoCapital, 0)
  const expuesto = cartera
    .filter((c) => c.exposicionDirecta)
    .reduce((s, c) => s + c.saldoCapital, 0)
  const perdida = cartera.reduce((s, c) => s + c.perdidaProxy, 0)
  const prioritarios = cartera.filter(
    (c) => c.nivelRiesgo === 'critico' || c.nivelRiesgo === 'vulnerable',
  ).length
  const capacidad = workspace.advisors.length * CAPACIDAD_SEMANAL_POR_ASESOR
  establecerCartera({
    cartera,
    distribucion,
    resumen: {
      saldoExpuesto: expuesto,
      carteraTotal: saldo,
      creditos: clients.reduce((s, c) => s + c.creditos, 0),
      clientesPrioritarios: prioritarios,
      perdidaProxy: perdida,
      capacidadSemanal: capacidad,
      contactadosSemana: 0,
    },
  })

  const outlook = new Map(monitor.agencies.map((a) => [a.agencia_id, a]))
  const agencias: AgenciaResumen[] = workspace.agencies.map((a) => {
    const responsable = workspace.advisors.find((s) => s.agencia_id === a.agencia_id)
    const n = conteo(a.clientes_por_nivel)
    const prob = outlook.get(a.agencia_id)
    return {
      agenciaId: a.agencia_id,
      ubigeo: a.ubigeo,
      nombre: a.nombre,
      provincia: titulo(a.departamento),
      jefe: responsable?.nombre ?? '—',
      asesores: a.asesores,
      creditos: a.creditos,
      saldoExpuesto: prob?.saldo_expuesto ?? 0,
      carteraTotal: a.saldo_capital,
      clientesCriticos: n.critico,
      clientesPrioritarios: n.critico + n.vulnerable,
      capacidadSemanal: a.asesores * CAPACIDAD_SEMANAL_POR_ASESOR,
      contactadosSemana: 0,
      perdidaProxy: Math.max(0, a.gasto_provisiones_esperado),
      latitud: prob?.latitud,
      longitud: prob?.longitud,
      nivelRiesgo:
        n.critico / a.clientes >= 0.05
          ? 'critico'
          : (n.critico + n.vulnerable) / a.clientes >= 0.1
            ? 'vulnerable'
            : n.expuesto / a.clientes >= 0.15
              ? 'expuesto'
              : 'bajo',
    }
  })
  establecerZona({
    agencias,
    zona: {
      nombre: workspace.zone_name,
      saldoExpuesto: expuesto,
      carteraTotal: saldo,
      creditos: agencias.reduce((s, a) => s + a.creditos, 0),
      clientesPrioritarios: prioritarios,
      clientesCriticos: distribucion[0]!.clientes,
      perdidaProxy: perdida,
      perdidaConIntervencion: Math.round(perdida * PERDIDA_RESTANTE_CON_INTERVENCION),
      capacidadSemanal: capacidad,
      contactadosSemana: 0,
    },
  })

  const asesores: AsesorResumen[] = workspace.advisors.map((a) => ({
    id: a.asesor_id,
    nombre: a.nombre,
    avatar: '',
    agencia: a.agencia,
    disponibilidad: 'disponible',
    capacidadSemanal: CAPACIDAD_SEMANAL_POR_ASESOR,
    contactosProgramados: Math.min(
      CAPACIDAD_SEMANAL_POR_ASESOR,
      conteo(a.clientes_por_nivel).critico + conteo(a.clientes_por_nivel).vulnerable,
    ),
  }))
  establecerAsesores(asesores)

  const ultimos = trend.slice(-6)
  const ultimo = trend.at(-1)
  establecerIndicadores({
    evolucion: ultimos.map((t) => ({ x: mes(t.periodo), y: Math.round(t.saldo_capital) })),
    saldoConAtraso: Math.round(ultimo?.saldo_con_atraso ?? 0),
    desglose: Object.fromEntries(
      workspace.agencies.map((a) => [
        a.agencia_id,
        {
          saldoConAtraso: Math.round(a.saldo_con_atraso),
          expuestos: conteo(a.clientes_por_nivel).expuesto,
        },
      ]),
    ),
  })
  const porNivel = Object.fromEntries(distribucion.map((d) => [d.nivel, d.clientes])) as Record<
    NivelRiesgo,
    number
  >
  const cortes: CorteCartera[] = ultimos.map((t) => ({
    id: t.periodo,
    etiqueta: mes(t.periodo, true),
    fechaCorte: `${t.periodo}-01`,
    saldoConAtraso: Math.round(t.saldo_con_atraso),
    saldoVulnerable: expuesto,
    creditosPorNivel: porNivel,
  }))
  if (cortes.length) establecerCortes(cortes)

  establecerVigilancia(vigilancia(monitor))
  return perfil
}
