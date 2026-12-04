# Módulos del frontend

Es la app web oficial (`apps/web`). Tiene login real con Supabase y roles reales; las evidencias con OCR usan la API real. Los modelos de ML se despliegan fuera de la plataforma. El resto de módulos sigue con datos de demostración.

| Módulo | Estado |
| --- | --- |
| Login y perfil (`/login`, menú de usuario) | Real: el rol `admin` ve el perfil jefe, `analyst` el asesor y `viewer` el asesor en solo lectura |
| Evidencias con OCR (Gestiones, pestaña Evidencias; Economía del expediente; Reportes del jefe) | Real: API, Storage y extracción con IA |
| Monitor de riesgos (`/clima`): probabilidad, ventana, confianza, señales y serie por agencia | Real vía API (`/api/v1/risk/forecast`). Mientras `RISK_MODEL_API_URL` esté vacío, la API usa un modelo simulado y la pantalla dice "modelo simulado". Contrato: `docs/contracts/risk-model-api.md` |
| Dashboard, escenarios, cartera, expediente, gestiones (registros), cifras de reportes y la exposición (clientes, saldo) del monitor | Demostración |

## Recorrido

1. `/clima`: consultar la predicción por agencia en el mapa de calor y revisar escenarios de vigilancia.
2. `/escenarios`: comparar la cartera bajo un escenario. El jefe puede activarlo; el asesor solo consulta.
3. `/mapa`: dirección anterior; lleva al mapa dentro de `/clima`.
4. `/cartera`: buscar por negocio, código o lugar; filtrar por agencia y riesgo.
5. `/cartera/:clienteId`: abrir el expediente y sus pestañas de negocio, economía, riesgo e historial.
6. `/gestiones?cliente=:clienteId`: registrar atención y seguir el caso (`&tab=evidencias` abre las evidencias).
7. `/reportes`: consultar la muestra y descargar un CSV.

## Qué funciona

### Monitor de riesgos

- Mapa territorial Folium con una capa de calor continua sobre La Libertad y Lambayeque. El degradado interpola la probabilidad prevista de cinco agencias ficticias dentro de los límites departamentales. El selector cambia el peligro (lluvias, inundación o viento) y el horizonte (7, 15 o 30 días).
- Panel por agencia con probabilidad, ventana estimada, confianza, clientes y saldo expuestos, evolución diaria y señales consideradas.
- Zoom con rueda del mouse, trackpad y controles. El botón de centrado devuelve la vista a La Libertad y Lambayeque.
- Las probabilidades son sintéticas: no provienen del modelo ni de SENAMHI, no representan áreas afectadas y no equivalen a un pronóstico oficial.
- Selección de agencia al pasar el cursor por su marcador, al hacer clic o desde un selector. El resumen del panel cambia al instante.
- Pestañas de clima e interrupciones viales.
- Panel contextual con acceso al escenario y al mapa.
- Enlaces a SENAMHI, ENFEN, SIGRID e INDECI.
- Escenarios ficticios; no se presentan como avisos oficiales descargados.

### Simulador

- Escenarios normal, moderado y fuerte.
- Reglas deterministas de demostración para riesgo, caída de ingresos y pérdida proxy.
- Comparación de intervención bajo una eficacia hipotética ajustable.
- Activación del escenario para el resto de las vistas y persistencia de la selección al recargar.

No ejecuta LightGBM ni SHAP. La probabilidad ilustrativa de atraso no equivale a PD regulatoria, y la pérdida proxy no equivale a pérdida esperada regulatoria. La intervención no acredita ahorro ni causalidad.

### Cartera y expediente

- Tabla en escritorio y minicards en celular.
- Filtros y búsqueda en los parámetros de URL.
- Apertura del expediente específico.
- Economía estimada con ingresos, gastos, obligaciones y excedente ajustado.
- Factores descriptivos del escenario, sin atribuirlos a SHAP.
- Acceso a la gestión e historial compartido.

La economía usa parámetros ilustrativos derivados de la cuota; no una evaluación financiera real.

### Gestiones

- Bandeja de casos y detalle en paralelo.
- Contacto, solicitud de evidencia, evaluación, propuesta, seguimiento, cierre y reapertura.
- Justificación obligatoria para cada registro.
- Evidencias reales en la pestaña «Evidencias»: foto del negocio o documento con datos (boleta, factura, cuaderno) en JPEG, PNG o WebP de hasta 10 MB. Los documentos se leen con IA, se revisan y se confirman; el resumen aparece en el expediente y en Reportes. Requiere la pasarela de extracción (`IMAGE_EXTRACTION_*`); sin ella, los datos se digitan a mano. El perfil de solo lectura puede ver, pero no subir ni confirmar.
- Fecha de próxima revisión para seguimiento.
- Historial con fecha y responsable.

Las propuestas no modifican contratos ni cronogramas. No se envían llamadas, SMS ni mensajes. La verificación sigue siendo manual. Los contactos, propuestas y seguimiento siguen siendo de demostración. No hay rutas optimizadas ni validación regulatoria. La IA puede equivocarse al leer un documento: siempre se revisa antes de confirmar.

### Reportes

- Saldos e impacto proxy de la muestra visible, no de toda la cartera de 10 000 créditos.
- Atención por agencia a partir de los registros de gestión locales; el resumen de evidencias sale de la API.
- Proyección ilustrativa a 36 meses.
- CSV con los datos de la vista.

No calcula provisiones regulatorias ni mezcla provisiones con pérdidas.

## Alcance por perfil

- **Jefe:** muestra completa, escenarios activables y reportes.
- **Asesor:** clientes asignados; sin activación del escenario ni exportación de reportes de zona.
- **Cliente externo:** fuera de esta versión.

El perfil sale del rol real de la sesión y ya no se puede cambiar desde la interfaz. Los controles de la interfaz no sustituyen la autorización de la API, que valida cada operación. Los datos que ve cada perfil (cartera, clientes asignados) siguen siendo de demostración.

## Persistencia y archivos

- `cauce.escenario.v1`: escenario seleccionado.
- `cauce.gestiones.v1`: estados e historial de demostración. Si se agota la cuota del navegador, se muestra un error y no se confirma la operación.
- Al cerrar sesión o cambiar de usuario se borran las claves `cauce.*` y la caché de datos.
- Las evidencias (fotos y documentos) ya no están en el navegador: se guardan en el servidor. Usar solo archivos de demostración, no documentación real de clientes.

La cartera operativa contiene ocho clientes de ejemplo. Los indicadores agregados del dashboard representan una cartera ficticia distinta de 10 000 créditos.

## Conexión futura

La sesión reside en `src/app/sesion.tsx` (`useSesion()`: rol, correo y `soloLectura`). El estado operativo y sus validaciones están en `src/app/operaciones.tsx`; los hooks de lectura, en `src/app/operaciones-contexto.ts`.

Al integrar el REST del backend en los módulos de demostración, reemplazar estas lecturas y mutaciones por servicios HTTP manteniendo los componentes. Los contratos de `src/lib/api/types.ts` son provisionales y deben cotejarse con el OpenAPI del backend.

Las vistas cargan por ruta para no incluir todos los módulos en el primer paquete.
