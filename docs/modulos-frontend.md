# Módulos del frontend

Es la app web oficial (`apps/web`). Tiene login real con Supabase y roles reales; las evidencias con OCR usan la API real. Los modelos de ML se despliegan fuera de la plataforma. El resto de módulos sigue con datos de demostración.

| Módulo | Estado |
| --- | --- |
| Login y perfil (`/login`, menú de usuario) | Real: el rol `admin` ve el perfil jefe, `analyst` el asesor y `viewer` el asesor en solo lectura |
| Evidencias con OCR (Gestión del expediente, pestaña Evidencias; Deuda; Reportes del jefe) | Real: API, Storage y extracción con IA |
| Monitor de riesgos (`/clima`): probabilidad, ventana, confianza, señales y serie por agencia | Real vía API (`/api/v1/risk/forecast`). Mientras `RISK_MODEL_API_URL` esté vacío, la API usa un modelo simulado y la pantalla dice "modelo simulado". Contrato: `docs/contracts/risk-model-api.md` |
| Dashboard, cartera, expediente, gestiones (registros), cifras de reportes y la exposición (clientes, saldo) del monitor | Demostración |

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
- Las probabilidades vienen de la API de predicción; la API identifica cuando utiliza el modelo simulado. No representan áreas afectadas ni equivalen a un pronóstico oficial de SENAMHI.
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
- Evidencias reales en la pestaña «Evidencias»: foto del negocio o documento con datos (boleta, factura, cuaderno) en JPEG, PNG o WebP de hasta 10 MB. Los documentos se leen con IA, se revisan y se confirman; el resumen aparece en el expediente y en Reportes. Requiere la pasarela de extracción (`IMAGE_EXTRACTION_*`); sin ella, los datos se digitan a mano. El perfil de solo lectura puede ver, pero no subir ni confirmar.
- Fecha de próxima revisión para seguimiento.
- Registro de actividad con fecha y responsable dentro de «Gestión».

Las propuestas no modifican contratos ni cronogramas. No se envían llamadas, SMS ni mensajes. La verificación sigue siendo manual. Los contactos, propuestas y seguimiento siguen siendo de demostración. No hay rutas optimizadas ni validación regulatoria. La IA puede equivocarse al leer un documento: siempre se revisa antes de confirmar.

### Reportes

- Saldos e impacto proxy de la muestra visible, no de toda la cartera de 10 000 créditos.
- Atención por agencia a partir de los registros de gestión locales; el resumen de evidencias sale de la API.
- Proyección ilustrativa a 36 meses.
- CSV con los datos de la vista.
- Si un asesor intenta abrir esta ruta, vuelve a su resumen; no exporta la cartera de la zona.

No calcula provisiones regulatorias ni mezcla provisiones con pérdidas.

## Alcance por perfil

- **Jefe:** muestra completa, gestión en el expediente y reportes.
- **Asesor:** clientes asignados y gestión en el expediente; sin exportación de reportes de zona.
- **Cliente externo:** fuera de esta versión.

El perfil sale del rol real de la sesión y ya no se puede cambiar desde la interfaz. Los controles de la interfaz no sustituyen la autorización de la API, que valida cada operación. Los datos que ve cada perfil (cartera, clientes asignados) siguen siendo de demostración.

## Persistencia y archivos

- El frontend usa un escenario sintético de referencia. No lee selecciones antiguas de `cauce.escenario.v1`.
- `cauce.gestiones.v1`: estados e historial de demostración. Si se agota la cuota del navegador, se muestra un error y no se confirma la operación.
- Al cerrar sesión o cambiar de usuario se borran las claves `cauce.*` y la caché de datos.
- Las evidencias (fotos y documentos) ya no están en el navegador: se guardan en el servidor. Usar solo archivos de demostración, no documentación real de clientes.

La cartera operativa contiene ocho clientes de ejemplo. Los indicadores agregados del dashboard representan una cartera ficticia distinta de 10 000 créditos.

## Conexión futura

La sesión reside en `src/app/sesion.tsx` (`useSesion()`: rol, correo y `soloLectura`). El estado operativo y sus validaciones están en `src/app/operaciones.tsx`; los hooks de lectura, en `src/app/operaciones-contexto.ts`.

Al integrar el REST del backend en los módulos de demostración, reemplazar estas lecturas y mutaciones por servicios HTTP manteniendo los componentes. Los contratos de `src/lib/api/types.ts` son provisionales y deben cotejarse con el OpenAPI del backend.

Las vistas cargan por ruta para no incluir todos los módulos en el primer paquete.
