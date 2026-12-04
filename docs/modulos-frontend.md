# Módulos del frontend

Primera versión navegable. Solo React y datos de demostración; no se ha construido ni modificado el backend.

## Recorrido

1. `/dashboard`: revisar el estado de la cartera, el equipo y los clientes prioritarios. El botón de notificaciones abre la bandeja de avisos.
2. `/clima`: consultar la predicción por agencia en el mapa de calor y revisar escenarios de vigilancia.
3. `/mapa`: dirección anterior; lleva al mapa dentro de `/clima`.
4. `/cartera`: buscar por negocio, código o lugar; filtrar por agencia y riesgo. El icono abre el expediente y la gestión en un panel lateral.
5. `/cartera/:clienteId`: enlace directo al expediente y sus pestañas. El regreso lleva a la cartera.
6. `/reportes`: consultar la muestra y descargar un CSV.

Las rutas anteriores `/gestiones` y `/escenarios` redirigen a Cartera y Monitor, respectivamente. Ya no aparecen como módulos.

## Flujo entre módulos

- Las notificaciones enlazan la cartera crítica, la evidencia pendiente, la vigilancia y el escenario de referencia.
- El monitor abre la cartera prioritaria y cada agencia del mapa ofrece acceso a su cartera.
- La predicción de una agencia enlaza su cartera con el filtro aplicado.
- Los escenarios de vigilancia muestran su detalle y enlazan con la cartera, sin simulador independiente.
- El expediente vuelve a la cartera. Si un asesor intenta abrir Reportes, la app lo devuelve a su resumen.
- Las minicards del panel de asesores abren el expediente del cliente.
- El resumen del asesor usa las mismas cifras, pestañas de riesgo y tarjetas de clientes que el panel de equipo del jefe. Las tarjetas del resumen abren el expediente en el panel de Cartera.

## Qué funciona

### Monitor de riesgos

- Mapa territorial Folium con una capa de calor continua sobre La Libertad y Lambayeque. El degradado interpola la probabilidad prevista de cinco agencias ficticias dentro de los límites departamentales. El selector cambia el peligro (lluvias, inundación o viento) y el horizonte (7, 15 o 30 días).
- Panel por agencia con probabilidad, ventana estimada, confianza, clientes y saldo expuestos, evolución diaria y señales consideradas.
- Zoom con rueda del mouse, trackpad y controles. El botón de centrado devuelve la vista a La Libertad y Lambayeque.
- Las probabilidades son sintéticas: no provienen del modelo ni de SENAMHI, no representan áreas afectadas y no equivalen a un pronóstico oficial.
- Selección de agencia al pasar el cursor por su marcador, al hacer clic o desde un selector. El resumen del panel cambia al instante.
- Pestañas de clima e interrupciones viales.
- Panel contextual con acceso a la cartera y al mapa.
- Enlaces a la cartera prioritaria y a la cartera de la agencia consultada.
- Enlaces a SENAMHI, ENFEN, SIGRID e INDECI.
- Escenarios ficticios; no se presentan como avisos oficiales descargados.

Los cálculos de demostración siguen usando escenarios sintéticos para mostrar riesgo y pérdida proxy, pero la interfaz no ofrece un simulador. No ejecuta LightGBM ni SHAP. La probabilidad ilustrativa de atraso no equivale a PD regulatoria.

### Cartera y expediente

- Tabla en escritorio y tarjetas en celular; cada registro muestra una línea lateral de 3 px y una etiqueta con icono y texto para comunicar el riesgo.
- La lista no dedica columnas al riesgo ni al estado de gestión. El estado aparece dentro del expediente.
- El botón con icono de expediente abre un panel desde la derecha. En celular ocupa todo el ancho; Escape y el botón de cierre devuelven el foco al registro.
- Filtros, búsqueda y cliente abierto viven en los parámetros de URL. Al cerrar el panel, la lista conserva sus filtros.
- La ruta `/cartera/:clienteId` mantiene los enlaces directos al expediente.
- La pestaña «Gestión» del expediente permite registrar contactos, revisar evidencias, proponer alternativas y seguir el caso sin abandonar la cartera.
- Acceso directo desde el mapa de agencias y desde las notificaciones.
- La pestaña «Deuda» muestra situación de pago, próximo vencimiento, días de atraso, cuota y capital pendiente. Usa los campos de la muestra; no inventa movimientos ni cronogramas.
- Factores descriptivos del escenario, sin atribuirlos a SHAP.
- El expediente ya no muestra una pestaña «Historial». La actividad registrada permanece en «Gestión».

La situación «Al día» describe los días de atraso registrados y no contradice un riesgo predictivo alto.

### Gestión dentro del expediente

- La lista de Cartera concentra la selección de clientes y sus filtros.
- Contacto, solicitud de evidencia, evaluación, propuesta, seguimiento, cierre y reapertura.
- Justificación obligatoria para cada registro.
- Evidencia JPG, PNG o PDF de hasta 1,5 MB por archivo.
- Archivo y revisión persistidos en el navegador, con descarga.
- Fecha de próxima revisión para seguimiento.
- Registro de actividad con fecha y responsable dentro de «Gestión».

Las propuestas no modifican contratos ni cronogramas. No se envían llamadas, SMS ni mensajes. La verificación sigue siendo manual. No hay OCR, autenticación de evidencias, rutas optimizadas ni validación regulatoria.

### Reportes

- Saldos e impacto proxy de la muestra visible, no de toda la cartera de 10 000 créditos.
- Atención por agencia a partir de los registros locales.
- Proyección ilustrativa a 36 meses.
- CSV con los datos de la vista.
- Si un asesor intenta abrir esta ruta, vuelve a su resumen; no exporta la cartera de la zona.

No calcula provisiones regulatorias ni mezcla provisiones con pérdidas.

## Alcance por perfil

- **Jefe:** muestra completa, gestión en el expediente y reportes.
- **Asesor:** clientes asignados y gestión en el expediente; sin exportación de reportes de zona.
- **Cliente externo:** fuera de esta versión.

Son controles de interfaz de una demo. La API real deberá autenticar y autorizar cada consulta y operación; cambiar de perfil aquí no constituye una sesión de seguridad.

## Persistencia y archivos

- El frontend usa un escenario sintético de referencia. No lee selecciones antiguas de `cauce.escenario.v1`.
- `cauce.gestiones.v1`: estados, historial y archivos de demostración.
- Los archivos se guardan como data URLs en `localStorage`. Si se agota la cuota, se muestra un error y no se confirma la operación.
- No subir documentación real de clientes. No hay cifrado, sincronización entre dispositivos ni retención corporativa.

La cartera operativa contiene ocho clientes de ejemplo. Los indicadores agregados del dashboard representan una cartera ficticia distinta de 10 000 créditos.

## Conexión futura

La sesión reside en `src/app/sesion.tsx`. El estado operativo y sus validaciones están en `src/app/operaciones.tsx`; los hooks de lectura, en `src/app/operaciones-contexto.ts`.

Al integrar el REST del backend, reemplazar estas lecturas y mutaciones por servicios HTTP manteniendo los componentes. Los contratos de `src/lib/api/types.ts` son provisionales y deben cotejarse con el OpenAPI del backend.

Las vistas cargan por ruta para no incluir todos los módulos en el primer paquete.
