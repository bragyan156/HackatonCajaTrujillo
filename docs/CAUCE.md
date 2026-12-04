# CAUCE – Plataforma de inteligencia climática y gestión preventiva del riesgo crediticio

## 1. Problemática identificada

Los eventos climáticos, como lluvias intensas, inundaciones y sequías, pueden afectar directamente las actividades económicas de los clientes de Caja Trujillo, especialmente de las micro y pequeñas empresas. Cuando un negocio pierde ingresos, interrumpe sus operaciones o enfrenta dificultades para abastecerse, su capacidad para cumplir con sus obligaciones financieras también se ve comprometida. Sin embargo, estas dificultades no siempre se convierten inmediatamente en atrasos: pueden generar nuevos endeudamientos, pagos parciales y un deterioro progresivo de la cartera que se manifiesta incluso meses después del evento. Para Caja Trujillo, esto representa un problema porque no siempre cuenta con información integrada que le permita anticipar qué clientes serán realmente vulnerables, identificar oportunamente las señales de deterioro y determinar dónde concentrar sus esfuerzos de intervención. Como consecuencia, puede terminar actuando cuando el cliente ya presenta dificultades de pago, asumiendo mayores costos de atención y cobranza, incrementos en las provisiones y pérdidas financieras que afectan su liquidez y capacidad para seguir colocando créditos.

## 2. ¿En qué consiste nuestra solución y cómo aborda la problemática?

**CAUCE es una plataforma de inteligencia climática y crediticia que permite a Caja Trujillo anticipar el impacto de los eventos climáticos sobre sus clientes, identificar el posible deterioro de su cartera y priorizar intervenciones preventivas para reducir las pérdidas financieras.**

La plataforma integra información climática, geográfica, económica y crediticia para identificar qué clientes podrían verse afectados, estimar cómo repercutiría esa afectación en sus negocios y capacidad de pago, y determinar qué intervenciones podrían ayudar a evitar que una situación de vulnerabilidad se convierta en mora.

A diferencia de una herramienta que únicamente muestra zonas expuestas a eventos climáticos, CAUCE analiza las condiciones particulares de cada cliente, considerando su actividad económica, comportamiento de pago, nivel de endeudamiento y capacidad de recuperación. Además, incorpora factores externos que pueden interrumpir la actividad económica, como bloqueos de carreteras, deslizamientos y paros que dificultan el transporte de personas y mercancías.

La plataforma clasifica a los clientes según su nivel de afectación esperada (verde, amarillo, naranja y rojo), diferenciando entre quienes están expuestos a un evento y quienes realmente presentan condiciones de vulnerabilidad económica y financiera. A partir de esta evaluación, genera alertas, prioriza los casos según su posible impacto financiero y propone acciones de atención diferenciadas.

CAUCE no reemplaza al asesor de negocios ni toma decisiones crediticias automáticas. Es una herramienta de apoyo que proporciona información para que los equipos de Riesgos y los asesores puedan intervenir oportunamente, considerando tanto la capacidad como la voluntad de pago del cliente.

Su principio es simple: **proteger la continuidad del negocio de los clientes para evitar el deterioro de la cartera y preservar la capacidad financiera de Caja Trujillo.**

## 3. ¿Cómo funcionaría nuestra solución?

**1. Integra información climática, geográfica y crediticia.**

Recibe información de la cartera de Caja Trujillo, como ubicación del cliente, actividad económica, segmento, saldo del crédito, historial de pagos, comportamiento de endeudamiento y calificación crediticia. Esta información se complementa con fuentes externas como SENAMHI, ENFEN, CENEPRED e INDECI, que proporcionan datos sobre condiciones climáticas, alertas, zonas de riesgo y eventos de emergencia. También considera información sobre interrupciones de conectividad, como bloqueos de carreteras y deslizamientos, cuando estos puedan afectar las actividades económicas.

**2. Anticipa los eventos y determina las zonas potencialmente afectadas (Modelo 1 — Climático).**

Un modelo de monitoreo geográfico y climático identifica los comunicados, pronósticos de lluvias (SENAMHI), índice de El Niño (ENFEN), susceptibilidad estructural (CENEPRED) e historial de emergencias (INDECI) por distrito (`ubigeo`) y mes (`periodo`). Con esta información, CAUCE determina la **criticidad climática** de cada distrito y los sectores económicos expuestos.

**3. Evalúa la vulnerabilidad económica y proyecta el atraso de cada cliente (Modelo 2 — Riesgo del Cliente).**

La plataforma cruza la criticidad climática del distrito donde opera el negocio (`ubigeo_negocio`) con el perfil particular del cliente (persona o empresa): su rubro específico y sensibilidad climática (lluvias/inundación, bloqueo de vías, sequía), tipo de local, modalidad de pago (cuotas mensuales o `cuota_unica` agrícola), historial de atrasos, pagos parciales, endeudamiento en el sistema financiero y apoyos previos.

A partir de este cruce y para un horizonte configurable (por ejemplo, 3 o 6 meses), CAUCE proyecta la probabilidad de deterioro y los **`dias_atraso_proyectado`** de cada crédito, diferenciando entre clientes simplemente expuestos y clientes realmente vulnerables.

**4. Detecta señales tempranas y traduce el riesgo a impacto financiero SBS.**

CAUCE complementa la evaluación climática con señales tempranas de comportamiento financiero (pagos parciales, retrasos recurrentes, incremento de deuda externa en otras entidades) y aplica de forma determinística las tablas vigentes de la **Resolución SBS N° 11356-2008** (y su modificatoria **Res. SBS N° 02368-2023**):

- Convierte los `dias_atraso_proyectado` en la **calificación interna proyectada** (`Normal`, `CPP`, `Deficiente`, `Dudoso` o `Pérdida`) según la tipología de crédito SBS (`Microempresa`, `Pequeña Empresa`, `Mediana Empresa` por ventas anuales ≥ S/ 5 millones, `Consumo` o `Hipotecario`).
- Calcula la **provisión requerida** prorrateando el saldo capital entre los **4 tramos de garantía** (`sin garantía`, `preferida`, `muy rápida realización` y `autoliquidable`), usando únicamente las **tasas fijas** (sin provisión procíclica y respetando las restricciones aplicables a Consumo).
- Determina el **gasto en provisiones** (`Provisión requerida − Provisión actual`) y la **nueva mora (> 30 días)** que impactarían los estados financieros de Caja Trujillo.

**5. Prioriza con criterio Pareto y recomienda acciones de intervención.**

La plataforma ordena los casos bajo un enfoque **Pareto (80/20)** según su impacto en el **gasto de provisiones** y probabilidad de deterioro, permitiendo concentrar los esfuerzos donde se evita la mayor pérdida financiera.

Para cada cliente propone una acción de atención según su nivel de afectación y situación financiera:

- **Afectación leve:** contacto preventivo, orientación financiera y seguimiento de pagos.
- **Afectación moderada:** evaluación de alternativas de reprogramación y ajustes en el cronograma de pagos.
- **Afectación severa:** evaluación individual de reprogramación, periodos de gracia u otros mecanismos de apoyo.
- **Afectación crítica:** evaluación especializada de alternativas de refinanciación y recuperación del negocio.

Las recomendaciones consideran los lineamientos y tratamientos establecidos dentro del marco normativo de la SBS, diferenciando los mecanismos de aplicación general de aquellos que requieren una evaluación individual. La reprogramación se considera como una primera alternativa cuando corresponde, mientras que la refinanciación se evalúa para situaciones de mayor complejidad.

**6. Optimiza la verificación y el trabajo de campo.**

CAUCE no reemplaza las visitas de los asesores, ya que estas siguen siendo fundamentales para verificar que el negocio exista y opere, así como para evaluar la capacidad y voluntad de pago del cliente. Su objetivo es hacerlas más eficientes mediante tres niveles de verificación:

- **Nivel 1. Verificación remota:** cruza la ubicación del cliente con información oficial sobre zonas afectadas, declaratorias de emergencia y reportes de organismos competentes.
- **Nivel 2. Evidencia digital asistida (OCR):** permite complementar la evaluación con evidencias disponibles del negocio, como cuadernos de ventas, boletas, facturas, registros de billeteras digitales (en línea con la Res. SBS N° 02368-2023) y fotografías incorporadas al expediente digital. La plataforma extrae los montos y movimientos mediante **OCR** y el asesor revisa y confirma la información.
- **Nivel 3. Visita presencial focalizada:** prioriza las visitas para clientes con afectaciones críticas, exposiciones crediticias elevadas o situaciones que requieren una evaluación cualitativa. El asesor recibe una ficha digital con información previa sobre el cliente, su exposición y sus señales de deterioro.

De esta manera, el asesor puede concentrar sus esfuerzos en los casos donde su intervención resulta más necesaria, reduciendo desplazamientos innecesarios y mejorando la preparación de cada visita.

**7. Acompaña al cliente durante la recuperación de su negocio.**

Antes del evento, el asesor cuenta con los canales de contacto registrados (WhatsApp, SMS o llamada) para enviar avisos preventivos con recomendaciones que ayuden a proteger la actividad económica del cliente, evitar nuevos endeudamientos innecesarios y orientarlo sobre las alternativas de apoyo disponibles. La comunicación hacia el cliente siempre es gestionada por el asesor.

Después del evento, CAUCE facilita la identificación de los clientes afectados y el seguimiento de las acciones aprobadas por el asesor. En los casos donde exista capacidad de recuperación, también permite identificar oportunidades de apoyo para la reconstrucción o reactivación del negocio, siempre considerando su capacidad de pago.

**8. Monitorea el deterioro de la cartera y evalúa el impacto financiero.**

CAUCE mantiene el seguimiento de los clientes intervenidos, especialmente de aquellos que recibieron reprogramaciones o refinanciaciones, debido a que el deterioro crediticio puede manifestarse progresivamente después del evento.

La plataforma identifica señales de recaída, nuevos atrasos y posibles cambios en la calificación crediticia, generando alertas para evaluar una segunda intervención antes de que la situación se agrave.

Además, proporciona a la Unidad de Riesgos y a los jefes de agencia indicadores sobre cartera expuesta, clientes vulnerables, deterioro potencial, provisiones estimadas y pérdidas que podrían evitarse mediante intervenciones oportunas.

Cada intervención y su resultado quedan registrados para evaluar la efectividad de las acciones y mejorar progresivamente los criterios de priorización. Asimismo, el sistema mantiene trazabilidad de versiones de datos, modelos, supuestos y seguimiento (*backtesting*) de las proyecciones frente a los atrasos reales observados, en alineamiento con el **Reglamento de Gestión de Riesgos de Modelo (Resolución SBS N° 00053-2023)**.

## 4. ¿Cómo evita el sobreendeudamiento y reduce el deterioro de la cartera?

Los efectos de un evento climático sobre un negocio no necesariamente generan mora de inmediato. Primero pueden producirse pérdidas de ingresos, dificultades de liquidez y problemas para mantener la actividad económica. Posteriormente, algunos clientes recurren a nuevos préstamos para cubrir sus obligaciones o recuperar sus negocios, aumentando su nivel de endeudamiento y su vulnerabilidad financiera.

CAUCE busca intervenir antes de que estas dificultades se conviertan en un deterioro crediticio.

**Prevención del sobreendeudamiento:**

- Antes del evento, identifica clientes vulnerables y proporciona orientación preventiva para reducir su exposición financiera.
- Después del evento, facilita la identificación de clientes que necesitan apoyo, priorizando alternativas de reprogramación y otros mecanismos permitidos antes de que recurran a nuevos endeudamientos innecesarios.
- Durante la recuperación, permite evaluar alternativas de financiamiento para reconstrucción o reactivación, considerando la capacidad de pago del cliente y la sostenibilidad de su negocio.
- Considera el comportamiento de endeudamiento para ajustar las recomendaciones de apoyo, nunca para excluir automáticamente al cliente.

**Reducción del deterioro de la cartera:**

- Detecta señales tempranas de dificultades financieras antes de que se produzcan atrasos.
- Prioriza las intervenciones según el impacto financiero potencial y la posibilidad de evitar el deterioro.
- Facilita la aplicación focalizada de mecanismos de apoyo dentro del marco normativo de la SBS.
- Monitorea a los clientes reprogramados y refinanciados para identificar recaídas.
- Permite evaluar la evolución de las calificaciones crediticias y el posible incremento de provisiones.

## 5. ¿Qué diferencia nuestra solución de otras alternativas existentes?

CAUCE no se limita a mostrar mapas de riesgo climático ni a identificar clientes ubicados en zonas expuestas. Su principal diferenciación consiste en conectar la información climática con el comportamiento financiero de cada cliente y con las decisiones de intervención de Caja Trujillo.

Sus principales elementos diferenciadores son:

- **Anticipación:** identifica posibles afectaciones antes de que se manifiesten en atrasos.
- **Integración:** relaciona información climática, geográfica, económica y crediticia.
- **Evaluación individual:** diferencia la exposición climática de la vulnerabilidad económica y financiera de cada cliente.
- **Detección temprana:** incorpora señales de comportamiento financiero para anticipar posibles dificultades de pago.
- **Recomendación de intervenciones:** propone alternativas de atención según el nivel de afectación y la situación del cliente.
- **Optimización del trabajo de campo:** ayuda a priorizar las visitas y proporciona información previa al asesor.
- **Seguimiento prolongado:** monitorea la evolución de los clientes después de recibir reprogramaciones o refinanciaciones.
- **Evaluación financiera:** estima el posible deterioro de la cartera y su impacto en las provisiones.
- **Decisión humana:** mantiene al asesor como responsable de validar la situación del cliente y aprobar las acciones correspondientes.

## 6. ¿Cómo garantiza valor continuo y no solo estacional?

CAUCE funciona como una herramienta permanente de gestión preventiva del riesgo de la cartera, no solamente como una plataforma que se activa cuando ocurre una emergencia.

Opera en tres momentos:

- **Vigilancia permanente:** monitorea las condiciones climáticas, los riesgos geográficos y las características de los clientes, considerando diferentes amenazas como lluvias, inundaciones, sequías y friajes.
- **Preparación preventiva:** identifica los sectores y clientes potencialmente vulnerables antes de las temporadas de mayor riesgo, facilitando simulaciones de escenarios y la planificación de intervenciones.
- **Respuesta y recuperación:** genera alertas, prioriza clientes, facilita la verificación de afectaciones y permite hacer seguimiento a las medidas de apoyo y a la evolución de la cartera.

Además, el seguimiento de clientes reprogramados y refinanciados permite que la plataforma mantenga su utilidad incluso después de finalizado el evento climático. La solución puede comenzar enfocándose en lluvias e inundaciones, por su relevancia para La Libertad, y posteriormente ampliar su cobertura a otros eventos y zonas geográficas.

## 7. Beneficios para Caja Trujillo

- **Reducción del deterioro crediticio:** permite identificar anticipadamente a los clientes vulnerables y evaluar intervenciones para evitar que sus dificultades se conviertan en mora.
- **Protección financiera:** facilita la estimación del posible incremento de provisiones y de las pérdidas asociadas al deterioro de la cartera.
- **Protección de la capacidad de colocación:** al contribuir a prevenir el deterioro de los créditos, puede ayudar a reducir la inmovilización de recursos asociada a mayores provisiones y preservar la capacidad de otorgar nuevos créditos.
- **Eficiencia operativa:** permite priorizar las visitas y distribuir mejor el tiempo de los asesores.
- **Gestión de riesgos:** proporciona información integrada para evaluar la exposición climática y financiera de la cartera.
- **Fidelización:** fortalece la relación con los clientes mediante una atención preventiva y orientada a proteger sus negocios.
- **Innovación:** incorpora inteligencia climática y crediticia en los procesos de gestión de riesgos.
- **Nuevas oportunidades:** facilita la identificación de clientes que podrían necesitar seguros, financiamiento de adaptación o alternativas de reconstrucción.

## 8. Beneficios para los clientes

- **Protección preventiva:** reciben alertas y recomendaciones antes de que los eventos climáticos afecten gravemente sus negocios.
- **Continuidad económica:** pueden acceder oportunamente a alternativas de apoyo para mantener o recuperar sus actividades.
- **Prevención del sobreendeudamiento:** reciben orientación y alternativas de atención que consideran su situación financiera.
- **Atención diferenciada:** las medidas de apoyo consideran la actividad económica y el nivel de afectación de cada cliente.
- **Evaluación más ágil:** pueden complementar la verificación de su situación con evidencias digitales, sin depender exclusivamente de una visita presencial.
- **Acompañamiento durante la recuperación:** reciben seguimiento para evaluar su evolución financiera y la sostenibilidad de su negocio.

## 9. Indicadores de éxito

Para evaluar el funcionamiento y los resultados de CAUCE se consideran los siguientes indicadores:

- Porcentaje de clientes vulnerables identificados y contactados preventivamente.
- Porcentaje de clientes con señales de deterioro detectadas antes del primer atraso.
- Tasa de mora a 30 y 60 días de los clientes intervenidos.
- Evolución de las calificaciones crediticias de los clientes afectados (normal, CPP, dudoso y pérdida).
- Porcentaje de clientes reprogramados que vuelven a presentar dificultades de pago.
- Tiempo promedio desde la identificación de la afectación hasta la intervención.
- Porcentaje de visitas priorizadas que concluyen en una intervención efectiva.
- Monto de cartera vulnerable y deterioro potencial estimado.
- Variación de provisiones y pérdidas estimadas en escenarios con y sin intervención.
- Costos operativos de verificación y atención de los clientes afectados.