import { useState } from 'react'
import { Link, Navigate } from 'react-router'
import { DownloadSimpleIcon } from '@phosphor-icons/react'
import { Encabezado, Seccion } from '@/components/Seccion'
import { Cifra } from '@/components/Cifra'
import { Boton } from '@/components/Boton'
import { GraficoArea } from '@/components/GraficoArea'
import { useCartera, useOperaciones } from '@/app/operaciones-contexto'
import { PronosticoProvisiones } from '@/features/credit_risk/components/PronosticoProvisiones'
import { ResumenEvidencia } from '@/features/evidence/components/ResumenEvidencia'
import { useSesion } from '@/app/sesion'
import { casoDe, ESTADOS } from '@/lib/gestion'
import { formatearPorcentaje, formatearSoles } from '@/lib/formato'

function celda(valor: string | number) {
  const seguro = typeof valor === 'string' && /^[=+\-@]/.test(valor) ? `'${valor}` : String(valor)
  return `"${seguro.replaceAll('"', '""')}"`
}

export function Reportes() {
  const cartera = useCartera()
  const { casos } = useOperaciones()
  const { perfil, escenario } = useSesion()
  const [mensaje, setMensaje] = useState('')
  if (perfil.id !== 'jefe') {
    return <Navigate to="/dashboard" replace />
  }
  const saldo = cartera.reduce((s, c) => s + c.saldoCapital, 0)
  const perdida = cartera.reduce((s, c) => s + c.perdidaProxy, 0)
  const atendidos = cartera.filter((c) => casoDe(casos, c.clienteId).historial.length > 0).length
  const cerrados = cartera.filter((c) => c.estadoGestion === 'cerrado').length
  const agencias = [...new Set(cartera.map((c) => c.agencia))]
  const serie = [0, 3, 6, 12, 18, 24, 36].map((mes, i) => ({ x: `Mes ${mes}`, y: Math.round(perdida * [0, 0.15, 0.35, 0.6, 0.75, 0.9, 1][i]!) }))

  function exportar() {
    const filas = [
      ['cliente_id', 'negocio', 'agencia', 'asesor', 'saldo_pen', 'riesgo', 'estado', 'perdida_proxy_pen', 'escenario'],
      ...cartera.map((c) => [c.clienteId, c.negocio, c.agencia, c.asesor, c.saldoCapital, c.nivelRiesgo, ESTADOS[c.estadoGestion], c.perdidaProxy, escenario.id]),
    ]
    const url = URL.createObjectURL(new Blob(['\uFEFF', filas.map((f) => f.map(celda).join(',')).join('\r\n')], { type: 'text/csv;charset=utf-8' }))
    const a = document.createElement('a')
    a.href = url
    a.download = `cauce-cartera-${escenario.id}.csv`
    a.click()
    setTimeout(() => URL.revokeObjectURL(url), 1000)
    setMensaje(`Descarga iniciada: ${cartera.length} clientes de la muestra.`)
  }

  return (
    <div className="mx-auto max-w-6xl">
      <Encabezado
        titulo="Reportes e impacto"
        etiqueta={`${cartera.length} clientes de la muestra · ${escenario.nombre}`}
        acciones={
          <>
            <Link to="/cartera" className="inline-flex min-h-11 items-center text-dato text-tinta-2 hover:text-white">Ver cartera</Link>
            <Boton variante="principal" onClick={exportar}><DownloadSimpleIcon size={17} aria-hidden />Exportar CSV</Boton>
          </>
        }
      />
      {mensaje ? <p role="status" className="-mt-6 mb-8 text-dato text-bajo">{mensaje}</p> : null}
      <div className="mb-10 grid gap-8 rounded-superficie border border-divisor bg-superficie p-6 sm:grid-cols-2 xl:grid-cols-4"><Cifra etiqueta="Saldo de cartera" valor={formatearSoles(saldo)} /><Cifra etiqueta="Clientes con gestión registrada" valor={atendidos} /><Cifra etiqueta="Gestiones cerradas" valor={cerrados} /><Cifra etiqueta="Pérdida potencial proxy" valor={formatearSoles(perdida)} /></div>
      <PronosticoProvisiones />
      <Seccion titulo="Atención por agencia">
        <div className="overflow-x-auto"><table className="w-full min-w-[600px] text-left text-dato"><caption className="sr-only">Atención por agencia</caption><thead className="border-b border-divisor text-meta text-gris"><tr>{['Agencia', 'Clientes', 'Con actividad registrada', 'Cobertura', 'Saldo'].map((h) => <th key={h} className="px-4 py-4 font-medium">{h}</th>)}</tr></thead><tbody>{agencias.map((a) => { const grupo = cartera.filter((c) => c.agencia === a); const hechos = grupo.filter((c) => casoDe(casos, c.clienteId).historial.length > 0).length; return <tr key={a} className="border-b border-divisor"><td className="px-4 py-5 text-white">{a}</td><td className="cifra px-4 py-5">{grupo.length}</td><td className="cifra px-4 py-5">{hechos}</td><td className="cifra px-4 py-5">{formatearPorcentaje(hechos / grupo.length)}</td><td className="cifra px-4 py-5">{formatearSoles(grupo.reduce((s, c) => s + c.saldoCapital, 0))}</td></tr> })}</tbody></table></div>
      </Seccion>
      <ResumenEvidencia titulo="Evidencia de la zona" descripcion="Datos reales de los documentos confirmados por los asesores; no incluye la cartera de demostración." detalle />
      <Seccion titulo="Proyección ilustrativa a 36 meses"><GraficoArea serie={serie} formatearValor={(v) => formatearSoles(v)} etiqueta="Proyección ilustrativa de pérdida proxy a 36 meses" /></Seccion>
    </div>
  )
}
