# Módulos del frontend

Primera versión navegable. Solo React y datos de demostración; no se ha construido ni modificado el backend.

## Recorrido

1. `/clima`: consultar la predicción por agencia en el mapa de calor y revisar escenarios de vigilancia.
2. `/escenarios`: comparar la cartera bajo un escenario. El jefe puede activarlo; el asesor solo consulta.
3. `/mapa`: dirección anterior; lleva al mapa dentro de `/clima`.
4. `/cartera`: buscar por negocio, código o lugar; filtrar por agencia y riesgo.
5. `/cartera/:clienteId`: abrir el expediente y sus pestañas de negocio, economía, riesgo e historial.
6. `/gestiones?cliente=:clienteId`: registrar atención y seguir el caso.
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
- Evidencia JPG, PNG o PDF de hasta 1,5 MB por archivo.
- Archivo y revisión persistidos en el navegador, con descarga.
- Fecha de próxima revisión para seguimiento.
- Historial con fecha y responsable.

Las propuestas no modifican contratos ni cronogramas. No se envían llamadas, SMS ni mensajes. La verificación sigue siendo manual. No hay OCR, autenticación de evidencias, rutas optimizadas ni validación regulatoria.

### Reportes

- Saldos e impacto proxy de la muestra visible, no de toda la cartera de 10 000 créditos.
- Atención por agencia a partir de los registros locales.
- Proyección ilustrativa a 36 meses.
- CSV con los datos de la vista.

No calcula provisiones regulatorias ni mezcla provisiones con pérdidas.

## Alcance por perfil

- **Jefe:** muestra completa, escenarios activables y reportes.
- **Asesor:** clientes asignados; sin activación del escenario ni exportación de reportes de zona.
- **Cliente externo:** fuera de esta versión.

Son controles de interfaz de una demo. La API real deberá autenticar y autorizar cada consulta y operación; cambiar de perfil aquí no constituye una sesión de seguridad.

## Persistencia y archivos

- `cauce.escenario.v1`: escenario seleccionado.
- `cauce.gestiones.v1`: estados, historial y archivos de demostración.
- Los archivos se guardan como data URLs en `localStorage`. Si se agota la cuota, se muestra un error y no se confirma la operación.
- No subir documentación real de clientes. No hay cifrado, sincronización entre dispositivos ni retención corporativa.

La cartera operativa contiene ocho clientes de ejemplo. Los indicadores agregados del dashboard representan una cartera ficticia distinta de 10 000 créditos.

## Conexión futura

La sesión reside en `src/app/sesion.tsx`. El estado operativo y sus validaciones están en `src/app/operaciones.tsx`; los hooks de lectura, en `src/app/operaciones-contexto.ts`.

Al integrar el REST del backend, reemplazar estas lecturas y mutaciones por servicios HTTP manteniendo los componentes. Los contratos de `src/lib/api/types.ts` son provisionales y deben cotejarse con el OpenAPI del backend.

Las vistas cargan por ruta para no incluir todos los módulos en el primer paquete.
