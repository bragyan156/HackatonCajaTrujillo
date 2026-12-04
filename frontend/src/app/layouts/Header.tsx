import { BellSimpleIcon as Bell, CaretDownIcon as ChevronDown, ListIcon as Menu, InfoIcon } from '@phosphor-icons/react'
import { useCallback, useState } from 'react'
import { Link } from 'react-router-dom'
import { PanelLateral } from '@/components/PanelLateral'
import { useSesion } from '@/app/sesion'
import { ORDEN_PERFILES, PERFILES } from '@/lib/mock/perfiles'
import type { PerfilId } from '@/lib/api/types'
import logo from '@/assets/marca/cauce-logo.png'
import { Notificaciones } from './Notificaciones'

const PUNTO: Record<string, string> = {
  normal: 'bg-bajo',
  moderado: 'bg-expuesto',
  fuerte: 'bg-rojo',
}

export function Header({ abrirMenu }: { abrirMenu: () => void }) {
  const { perfil, cambiarPerfil, escenario } = useSesion()
  const [informacion, setInformacion] = useState(false)
  const [notificaciones, setNotificaciones] = useState(false)
  const [avisosVistos, setAvisosVistos] = useState(false)
  const cerrarInformacion = useCallback(() => setInformacion(false), [])
  const cerrarNotificaciones = useCallback(() => setNotificaciones(false), [])

  return (
    <header className="sticky top-0 z-10 flex h-header items-center gap-2 border-b border-divisor bg-fondo/90 px-4 backdrop-blur sm:gap-4 lg:px-8">
      <button type="button" onClick={abrirMenu} aria-label="Abrir menú" className="rounded-control p-2 text-white hover:bg-hover lg:hidden">
        <Menu className="size-5" aria-hidden />
      </button>
      <Link to="/dashboard" aria-label="CAUCE, ir al resumen" className="flex min-w-0 items-center gap-2 lg:hidden">
        <img src={logo} alt="CAUCE" className="h-6 w-auto shrink-0" />
      </Link>

      <div className="hidden min-w-0 items-center gap-2.5 lg:flex">
        <span className={`size-2 shrink-0 ${PUNTO[escenario.severidad]}`} aria-hidden />
        <span className="etiqueta truncate text-gris">
          Escenario de referencia
          <span className="ml-2.5 text-tinta">{escenario.nombre}</span>
        </span>
      </div>

      <div className="ml-auto flex items-center gap-1">
        <button type="button" aria-label="Información del prototipo" title="Información del prototipo" onClick={() => setInformacion(true)} className="rounded-control p-2 text-gris hover:bg-hover hover:text-white">
          <InfoIcon size={20} aria-hidden />
        </button>
        <button
          type="button"
          className="relative p-2.5 text-gris transition-colors hover:bg-hover hover:text-tinta"
          aria-label={avisosVistos ? 'Notificaciones' : 'Notificaciones, hay avisos nuevos'}
          aria-haspopup="dialog"
          title="Notificaciones"
          onClick={() => {
            setNotificaciones(true)
            setAvisosVistos(true)
          }}
        >
          <Bell className="size-5" aria-hidden />
          {!avisosVistos ? <span className="absolute right-2 top-2 size-1.5 bg-rojo" aria-hidden /> : null}
        </button>

        <label className="relative flex items-center">
          <span className="sr-only">Perfil</span>
          <select
            aria-label="Perfil"
            value={perfil.id}
            onChange={(e) => cambiarPerfil(e.target.value as PerfilId)}
            className="etiqueta appearance-none bg-transparent py-2.5 pl-3 pr-8 text-tinta transition-colors hover:bg-hover"
          >
            {ORDEN_PERFILES.map((id) => (
              <option key={id} value={id} className="bg-superficie-alta">
                {PERFILES[id].cargo}
              </option>
            ))}
          </select>
          <ChevronDown
            className="pointer-events-none absolute right-2 size-3.5 text-gris"
            aria-hidden
          />
        </label>
      </div>
      {notificaciones ? <Notificaciones cerrar={cerrarNotificaciones} /> : null}
      {informacion ? (
        <PanelLateral modal titulo="Información del prototipo" cerrar={cerrarInformacion}>
          <dl className="space-y-6 text-dato">
            <div><dt className="mb-2 font-semibold text-white">Origen de la información</dt><dd className="text-tinta-2">Todos los datos son sintéticos. No hay conexión al core ni a bases reales de Caja Trujillo. El simulador usa reglas ilustrativas, no LightGBM ni SHAP. Los eventos del monitor no son avisos oficiales descargados.</dd></div>
            <div><dt className="mb-2 font-semibold text-white">Alcance de las cifras</dt><dd className="text-tinta-2">Los indicadores representan 10 000 créditos. El equipo muestra 4 asesores y una muestra de 8 clientes; la disponibilidad es simulada. El mes de corte cambia cifras, distribución y gráfico hasta esa fecha. Las fotografías mensuales son ficticias y los saldos no se suman entre meses. El escenario activo sigue ajustando el riesgo; este filtro no cambia el equipo ni el mapa.</dd></div>
            <div><dt className="mb-2 font-semibold text-white">Atraso y riesgo</dt><dd className="text-tinta-2">El saldo con atraso suma capital de créditos con al menos un día de atraso, no cuotas vencidas ni mora regulatoria. El riesgo predictivo puede incluir créditos al día. Ninguna estimación aprueba ni modifica un crédito.</dd></div>
            <div><dt className="mb-2 font-semibold text-white">Mapa y conexiones</dt><dd className="text-tinta-2">Las ubicaciones señalan ciudades aproximadas, no oficinas verificadas. La capa de calor usa probabilidades sintéticas por agencia; no proviene del modelo ni de SENAMHI. La cartografía de OpenStreetMap requiere conexión. Si el mapa no carga, usa el selector de agencias.</dd></div>
            <div><dt className="mb-2 font-semibold text-white">Registros locales</dt><dd className="text-tinta-2">Contactos, propuestas, seguimiento y evidencias se guardan en este navegador. Usa solo archivos de demostración. No se envían mensajes ni se ejecutan cambios contractuales. Los perfiles son simulados y no sustituyen autenticación del backend.</dd></div>
          </dl>
        </PanelLateral>
      ) : null}
    </header>
  )
}
