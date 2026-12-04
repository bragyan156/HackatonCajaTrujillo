import { useState } from 'react'
import { Link, Navigate } from 'react-router'
import { DownloadSimpleIcon } from '@phosphor-icons/react'
import { Encabezado, Seccion } from '@/components/Seccion'
import { Cifra } from '@/components/Cifra'
import { Boton } from '@/components/Boton'
import { Desplegable } from '@/components/Desplegable'
import { Pestanas } from '@/components/Pestanas'
import { GraficoArea } from '@/components/GraficoArea'
import { useCartera, useOperaciones } from '@/app/operaciones-contexto'
import { PronosticoProvisiones } from '@/features/credit_risk/components/PronosticoProvisiones'
import { ResumenEvidencia } from '@/features/evidence/components/ResumenEvidencia'
import { useSesion } from '@/app/sesion'
import { casoDe, ESTADOS } from '@/lib/gestion'
import { formatearPorcentaje, formatearSoles } from '@/lib/formato'
import { AtencionAgencias } from './AtencionAgencias'

function celda(valor: string | number) {
  const seguro = typeof valor === 'string' && /^[=+\-@]/.test(valor) ? `'${valor}` : String(valor)
  return `"${seguro.replaceAll('"', '""')}"`
}

export function Reportes() {
  const cartera = useCartera()
  const { casos } = useOperaciones()
  const { perfil, escenario } = useSesion()
  const [mensaje, setMensaje] = useState('')
  const [vista, setVista] = useState('pronostico')
  if (perfil.id !== 'jefe') {
    return <Navigate to="/dashboard" replace />
  }
  const saldo = cartera.reduce((s, c) => s + c.saldoCapital, 0)
  const perdida = cartera.reduce((s, c) => s + c.perdidaProxy, 0)
  const atendidos = cartera.filter((c) => casoDe(casos, c.clienteId).historial.length > 0).length
  const cerrados = cartera.filter((c) => c.estadoGestion === 'cerrado').length
  const agencias = [...new Set(cartera.map((c) => c.agencia))]
  const cobertura = cartera.length ? atendidos / cartera.length : 0
  const atencion = agencias.map((nombre) => {
    const grupo = cartera.filter((c) => c.agencia === nombre)
    return {
      nombre,
      clientes: grupo.length,
      atendidos: grupo.filter((c) => casoDe(casos, c.clienteId).historial.length > 0).length,
      saldo: grupo.reduce((s, c) => s + c.saldoCapital, 0),
    }
  })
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
        etiqueta={`${cartera.length} clientes · Zona Norte`}
        acciones={
          <>
            <Link to="/cartera" className="inline-flex min-h-11 items-center text-dato text-tinta-2 hover:text-white">Ver cartera</Link>
            <Boton variante="principal" onClick={exportar}><DownloadSimpleIcon size={17} aria-hidden />Exportar CSV</Boton>
          </>
        }
      />
      {mensaje ? <p role="status" className="-mt-6 mb-8 text-dato text-bajo">{mensaje}</p> : null}
      <div className="mb-4 grid grid-cols-2 gap-3 sm:grid-cols-3 sm:gap-4">
        <div className="col-span-2 rounded-superficie border border-divisor bg-superficie p-5 sm:col-span-1"><Cifra etiqueta="Saldo de cartera" valor={formatearSoles(saldo)} /></div>
        <div className="rounded-superficie border border-divisor bg-superficie p-4 [&_.numero]:text-subtitulo sm:p-5 sm:[&_.numero]:text-titulo"><Cifra etiqueta="Cobertura de gestión" valor={formatearPorcentaje(cobertura)} nota={`${atendidos} de ${cartera.length} clientes`} /></div>
        <div className="rounded-superficie border border-divisor bg-superficie p-4 [&_.numero]:text-subtitulo sm:p-5 sm:[&_.numero]:text-titulo"><Cifra etiqueta="Pérdida potencial proxy" valor={formatearSoles(perdida)} /></div>
      </div>
      <div className="mb-8 flex flex-wrap items-center justify-between gap-3 text-meta text-gris">
        <span className="rounded-full border border-divisor px-3 py-1">Cartera de demostración</span>
        <span>{escenario.nombre}</span>
      </div>
      <Pestanas
        etiqueta="Vista de reportes"
        items={[{ id: 'pronostico', titulo: 'Pronóstico' }, { id: 'gestion', titulo: 'Gestión' }, { id: 'evidencias', titulo: 'Evidencias' }]}
        valor={vista}
        cambiar={setVista}
      >
        {vista === 'pronostico' ? <PronosticoProvisiones /> : null}
        {vista === 'gestion' ? (
          <>
            <div className="mb-6 grid gap-4 sm:grid-cols-2">
              <div className="rounded-superficie border border-divisor p-5"><Cifra etiqueta="Clientes con gestión registrada" valor={atendidos} /></div>
              <div className="rounded-superficie border border-divisor p-5"><Cifra etiqueta="Gestiones cerradas" valor={cerrados} /></div>
            </div>
            <AtencionAgencias agencias={atencion} />
            <Desplegable titulo="Ver proyección ilustrativa a 36 meses">
              <p className="mb-5 text-meta text-gris">Ilustración con la pérdida proxy de la muestra. No es un pronóstico del modelo.</p>
              <Seccion titulo="Proyección ilustrativa a 36 meses"><GraficoArea serie={serie} formatearValor={(v) => formatearSoles(v)} etiqueta="Proyección ilustrativa de pérdida proxy a 36 meses" /></Seccion>
            </Desplegable>
          </>
        ) : null}
        {vista === 'evidencias' ? (
          <ResumenEvidencia titulo="Evidencia de la zona" descripcion="Documentos confirmados por los asesores. No incluye la cartera de demostración." detalle />
        ) : null}
      </Pestanas>
    </div>
  )
}
