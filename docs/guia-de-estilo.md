# Guía de estilo de CAUCE

## Criterio vigente

De la web del Cajathon tomamos **solo la paleta de colores**. La composición, la tipografía, las formas y los componentes son propios de CAUCE. No usamos su estética pixelada, los titulares resaltados en rojo ni las etiquetas en mayúsculas.

Los tokens viven en `apps/web/src/styles/tokens.css`.

## Marca

El logo aprobado está en `apps/web/scripts/assets/logo-origen.png`. El comando `pnpm --filter @repo/web marca` recorta la marca completa y la «C» para espacios cuadrados, y genera los recursos de `apps/web/src/assets/marca` y `apps/web/public/icons`. La imagen de origen ya tiene transparencia. Repite el comando cuando cambie la imagen.

- Menú expandido: logo completo.
- Menú contraído: «C» recortada del logo.
- Encabezado móvil y menú móvil: logo completo.
- Favicon, icono de iOS e iconos de la PWA: «C» centrada sobre `#161616`.

No recolorear ni deformar el logo. El texto alternativo nombra CAUCE.

## Paleta

| Uso | Color |
|---|---|
| Acento de marca | `#F5220F` |
| Botón principal con texto blanco pequeño | `#B8180B` |
| Fondo | `#000000` |
| Superficie | `#161616` |
| Menú y paneles | `#1C1C1C` |
| Hover | `#2E2E2E` |
| Texto principal | `#F2F2F2` |
| Texto secundario | `#BDBDBD` |
| Metadatos | `#B0B0B0` |
| Divisores | `#3A3A3A` / `#525252` |

Los últimos neutros amplían la paleta para aumentar contraste por petición del usuario.

### Riesgo

Bajo: `#2FBF71`. Expuesto: `#F5C400`. Vulnerable: `#FF8A1F`. Crítico: `#FF6254`, más claro para texto pequeño sobre gris oscuro.

Estos colores semánticos son propios, no extraídos del sitio. Cada nivel lleva un icono Phosphor distinto y texto además del color.

### Jerarquía

- Fondos oscuros y texto claro sostienen la estructura.
- El rojo señala acciones y atención prioritaria; no rellena todas las superficies.
- El estado de pago y el riesgo futuro son conceptos separados.
- Las letras del menú lateral son blancas, incluso en opciones no seleccionadas.

## Tipografía de la primera versión

- **Manrope**: títulos e identidad.
- **Inter**: cuerpo, controles, cifras y tablas.
- Escala: 36, 28, 24, 20, 16, 14 y 12 px.
- Cifras tabulares; etiquetas con capitalización normal.
- Sin Chakra Petch ni Space Mono.

## Componentes propios

- Radios de 8 px en controles y 12 px en superficies.
- Una superficie compartida para los indicadores, sin una card por cifra.
- Minicards para los asesores: nombre, agencia y conteo de mayor riesgo. Sin cupos ni texto de disponibilidad; el estado aparece como punto en la esquina inferior derecha del avatar, con etiqueta accesible y tooltip.
- Cada asesor tiene un retrato SVG Lorelei (Lisa Wischofsky / DiceBear, CC0), con un fondo pastel propio. Los avatares están en `apps/web/src/assets/avatares/` y se integran como SVG inline en el paquete de la app para evitar errores de rutas y peticiones independientes. Si una imagen falla, se muestran iniciales. Los fondos identifican personas, no niveles de riesgo.
- Panel lateral desde la derecha al seleccionar un asesor. Clientes asignados y saldo asignado comparten una fila.
- Cuatro pestañas de severidad con conteos: crítico, vulnerable, expuesto y bajo. Se navegan con flechas, Inicio y Fin; sin opción «Todos» ni selector.
- Pestañas con tintes semánticos suaves: fondo al 4 % en reposo, 12 % en selección y borde al 25 %. Las minicards de clientes usan gris grafito `#272727`, texto claro y una línea lateral de 3 px del color de riesgo al 55 %. En hover, el fondo pasa a `#303030`. Sin fondos pastel, degradados ni contorno de color completo.
- Los clientes aparecen en minicards de negocio, lugar y deuda pendiente. Cada una enlaza a su expediente específico.
- «Estado general de la cartera» es el único título principal, sin repetirlo dentro del bloque de indicadores. El filtro «Mes de corte» cambia cifras, distribución, fecha del encabezado y serie del gráfico. Se mantiene a la derecha del título en escritorio; en celular queda debajo.
- El filtro se alinea a la derecha del título en escritorio. En celular ocupa una fila debajo del título, antes de los indicadores.
- Mapa de agencias con detalle contextual al seleccionar un marcador.
- Selector de agencias con Radix Select: lista propia, radios de 12 px, opciones de 44 px, fondo gris suave, marca de selección y entrada de 160 ms. Soporta teclado y respeta movimiento reducido. No usa el menú nativo del navegador.
- Espacios amplios y divisores finos; sin banners de marca ni cajas anidadas.

## Iconos

Usamos **Phosphor Icons para React** (`@phosphor-icons/react`), con pesos regular y duotone. Sustituye a Lucide en todo el frontend. Tamaños habituales: 16 a 24 px; iconos de identidad hasta 26 px. Los controles con solo icono llevan un nombre accesible.

## Navegación

El menú de escritorio empieza contraído a 72 px. Se expande a 240 px mientras el cursor está sobre él y se contrae al salir, sin temporizador ni botón. Con teclado se expande mientras alguno de sus enlaces tiene foco visible. Un clic con mouse no lo mantiene abierto tras retirar el cursor. El menú contraído conserva nombres accesibles y ayudas al pasar el cursor.

En celular hay un menú desplegable y navegación inferior. Los diálogos contienen el foco, permiten cerrar con Escape y devuelven el foco al control de apertura.

El botón de notificaciones abre un panel lateral con avisos de cartera crítica, evidencias pendientes, vigilancia y escenario activo. Cada aviso lleva a la vista relacionada. El punto rojo marca avisos sin abrir y desaparece al consultar el panel; ese estado no persiste al recargar. Los avisos combinan datos sintéticos y no son alertas oficiales.

## Gráficos y mapa

El gráfico de área parte de `dashboard-tabla.jpg`: degradado suave, rejilla tenue y detalle al pasar el cursor. No copia la estética tipográfica del evento.

El mapa es un HTML de Folium precalculado para demostración. Muestra ubicaciones aproximadas de ciudades, no oficinas ni daños verificados. La capa de calor interpola la probabilidad prevista de cada agencia y se recorta a los límites de La Libertad y Lambayeque; combina una rampa de crema a rojo oscuro y no dibuja halos alrededor de los marcadores. El mapa usa OpenStreetMap y requiere conexión para cargar la cartografía. Responde a la rueda del mouse y al trackpad, y el control de centrado recupera la vista de la zona. En escritorio, el mapa y el panel comparten una altura máxima de 600 px; el panel desplaza su contenido si no cabe. Un selector permite consultar las agencias aunque el mapa no cargue.

## Datos y lenguaje

Todas las cifras son sintéticas. Los indicadores agregados representan 10 000 créditos; la sección de asesores muestra 4 asesores y 8 clientes de ejemplo. No son conjuntos de igual tamaño.

Los desgloses de atraso y riesgo por agencia suman los totales de la zona. La historia por agencia distribuye la serie consolidada en proporción al saldo al corte, con ajuste de redondeo en la última agencia. Es un supuesto de demostración, no historia observada.

El filtro temporal usa seis fotografías ficticias de julio a diciembre de 2026. El gráfico termina en el mes elegido, sin puntos futuros; los saldos son stocks al corte, no acumulaciones entre meses. El escenario activo sigue ajustando el saldo vulnerable y la distribución con las reglas existentes. Elegir un mes no cambia el escenario, el equipo ni el mapa.

La vista principal usa títulos, cifras y acciones. Evitar descripciones pequeñas y notas repetidas. El botón «Información del prototipo» reúne procedencia, supuestos y limitaciones en un modal. No borrar estas aclaraciones de la documentación ni presentar las cifras como resultados reales.

El saldo con atraso representa capital de créditos con al menos un día de atraso; no cuotas vencidas ni mora regulatoria. El saldo vulnerable o crítico corresponde al escenario predictivo.

La disponibilidad de los asesores es simulada, no presencia en tiempo real. Las decisiones crediticias requieren revisión humana. Aplica `stop-slop-es` al texto visible.

## Accesibilidad

- No depender del color para comunicar riesgo o disponibilidad.
- Texto pequeño sobre rojo: usar `#B8180B` en vez de `#F5220F`.
- Foco visible y controles con nombres descriptivos.
- Respetar la preferencia de movimiento reducido.

Esta guía no es el manual de marca oficial de Caja Trujillo.
