# Datos del cliente que usa CAUCE (versión alineada con el owner y el modelo climático)

Listado de los datos del cliente y su crédito que alimentan la plataforma, con una definición breve y entendible para cada uno.

> **Notas generales:**
> - El sistema separa claramente **inteligencia artificial** y **cálculo financiero normativo** en 4 pasos (ver Sección 0): el ML llega hasta estimar la criticidad climática del distrito y los `dias_atraso_proyectado`; todo el cálculo de calificación, provisiones y nueva mora es determinístico con las tablas SBS.
> - Los datos personales (DNI, RUC, nombres y dirección) **no** se usan; el cliente se identifica con un código anónimo (`cliente_id`).
> - **Los ingresos solo se registran al momento del desembolso.** Después el cliente no vuelve a entregar información, salvo que pida otro crédito, un beneficio o reciba una visita del asesor.
> - Un cliente puede tener **más de un crédito**, y un crédito puede tener **varias garantías** (hasta 4 tramos SBS).

---

## 0. Relación entre Datos del Cliente, Modelo ML y Cálculos SBS

```mermaid
flowchart LR
  M1["1. Modelo ML Clima<br/>(ubigeo × periodo)"] --> C["2. Cruce con Cliente<br/>(ubigeo_negocio + periodo_corte)"]
  C --> M2["3. Pronóstico de Atraso<br/>(dias_atraso_proyectado)"]
  M2 --> SBS["4. Cálculos Propios SBS<br/>(Res. 11356-2008 + 02368-2023)"]
```

1. **Modelo ML 1 (Clima):** identifica distritos críticos y probabilidad de emergencia (`distrito_critico_clima`, `prob_emergencia_climatica`).
2. **Cruce con datos del cliente:** une esa criticidad por `(ubigeo_negocio, periodo_corte)` con el rubro/sensibilidad del negocio, historial de pagos, deuda externa y apoyos previos.
3. **Pronóstico de atraso del cliente:** traduce el choque climático + fragilidad financiera en **`dias_atraso_proyectado`** al horizonte definido (ej. 3 o 6 meses).
4. **Cálculos propios SBS (sin ML):** aplica las tablas fijas de la **Res. SBS N° 11356-2008** (y su modificatoria **Res. SBS N° 02368-2023**) sobre toda la cartera y luego filtra por clientes/zonas críticas.

---

## 1. Perfil del cliente y su negocio

| Dato | Qué significa |
|---|---|
| `cliente_id` | Código anónimo que identifica al cliente (reemplaza al DNI/RUC en el análisis). |
| `tipo_persona` | Si es persona natural o persona jurídica. |
| `fuente_ingreso` | De dónde viene su dinero: negocio propio, empleo dependiente o trabajo independiente. Es distinto de si es persona natural o jurídica. |
| `ciiu_codigo` | Código oficial de la actividad económica del cliente. |
| `actividad_economica` | Rubro específico al que se dedica (bodega, transporte de carga, cultivo de arroz, etc.). |
| `sector_economico` | Gran grupo al que pertenece la actividad: agricultura, comercio, transporte, servicios, etc. |
| `ubigeo_negocio` | Código de distrito de **6 dígitos** (`char(6)`) donde funciona el negocio o trabaja el cliente. **Llave principal para cruzar con el clima** (usa la misma tabla de equivalencia de distritos nuevos que HDX/CENEPRED). |
| `ubigeo_domicilio` | Código de distrito de **6 dígitos** donde vive el cliente; sirve si su casa y su negocio están en zonas distintas. |
| `latitud` / `longitud` | Ubicación exacta del negocio en el mapa (opcional; sirve para cruzar con zonas críticas, no entra cruda al modelo). |
| `tipo_local` | Dónde opera: local propio, alquilado, puesto de mercado, ambulante o sin local. |
| `num_trabajadores` | Cuántas personas trabajan en el negocio. |
| `fecha_inicio_actividad` | Desde cuándo tiene su negocio o empleo actual. |
| `fecha_primer_desembolso` | Fecha de su primer desembolso con Caja Trujillo; marca desde cuándo es cliente. |
| `canal_contacto` | Por dónde se puede contactar al cliente (WhatsApp, SMS o llamada). Es información para el asesor: **quien se comunica con el cliente es el asesor**, no el sistema. |

## 2. Agencia y asesor (gestión operativa)

> Estos datos son para asignar alertas y filtrar reportes por agencia o asesor; no entran como variables predictivas al modelo de riesgo.

| Dato | Qué significa |
|---|---|
| `agencia_id` | Agencia donde se atiende al cliente. Es distinta del asesor. |
| `asesor_inicial_id` | Asesor que otorgó el primer crédito. |
| `asesor_actual_id` | Asesor que atiende hoy al cliente y a quien se envían las alertas. |

## 3. Sensibilidad del rubro frente al clima

> La Caja no tiene estos datos: **los construye el equipo de CAUCE** (a partir de CENEPRED y del tipo de actividad). Cada rubro tiene una calificación de 1 (poco sensible) a 5 (muy sensible).

| Dato | Qué significa |
|---|---|
| `sensibilidad_lluvia_inund` | Qué tanto lo afectan las lluvias e inundaciones (ej. un puesto de mercado o un cultivo de arroz = 5). |
| `sensibilidad_bloqueo_vias` | Qué tanto depende de que las vías estén abiertas (ej. transporte de carga = 5). |
| `sensibilidad_sequia` | Qué tanto lo afecta la falta de agua (ej. agricultura de secano = 5). |
| `dependencia_climatica_max` | La mayor sensibilidad climática del rubro; un resumen rápido. |

## 4. El crédito

| Dato | Qué significa |
|---|---|
| `credito_id` | Código que identifica cada crédito. Un cliente puede tener más de uno. |
| `tipo_credito_sbs` | Tipología regulatoria SBS: microempresa, pequeña empresa, consumo, hipotecario o corporativo. Define qué tabla de calificación y provisión aplica. |
| `producto` | Producto comercial de la Caja (ej. capital de trabajo, activo fijo, campaña agrícola, personal). |
| `destino_credito` | Para qué se usa el dinero: capital de trabajo, activo fijo o consumo. |
| `moneda` | Soles (PEN) o dólares (USD). |
| `monto_desembolsado` | Dinero que se le prestó al inicio. |
| `saldo_capital` | Saldo vigente de capital al último corte; es el monto expuesto de la Caja. |
| `monto_cuota` | Lo que debe pagar en cada cuota. |
| `tipo_cuota` | Si paga **cuotas mensuales** o una **cuota única** (típico del crédito agrícola, que se paga al cosechar). |
| `tasa_interes_tea` | Tasa de interés anual del crédito. |
| `plazo_dias` | Duración programada del crédito, expresada en días. |
| `cuotas_pagadas` | Cuántas cuotas ya canceló. |
| `fecha_desembolso` | Cuándo empezó el crédito. |
| `fecha_vencimiento` | Fecha programada de término del crédito (puede haber créditos ya vencidos que siguen activos). |
| `fecha_cancelacion` | Fecha real en que se terminó de pagar el crédito (vacía mientras siga activo). |
| `estado_credito` | Situación actual: vigente, vencido, judicial, cancelado, castigado o vendido. |

## 5. Garantías del crédito (4 tramos SBS)

> Un crédito puede tener varias garantías a la vez. Se registra **una fila por cada garantía** y el saldo se **reparte** entre ellas de modo que **la suma de todos los tramos sea exactamente igual al `saldo_capital`**. Se aplican únicamente las **tasas fijas** de la Resolución SBS 11356-2008 (**sin provisión procíclica**).

| Dato | Qué significa |
|---|---|
| `tipo_garantia` | Los 4 tipos de respaldo SBS: `sin_garantia`, `preferida`, `muy_rapida_realizacion` o `autoliquidable`. |
| `valor_garantia` | Cuánto vale esa garantía si hay que ejecutarla. |
| `saldo_asignado` | Parte del saldo capital que cubre este tramo de garantía. |
| `cobertura_garantia_pct` | Porcentaje de la deuda total del crédito que cubre esta garantía. |
| `provision_por_tramo` | Dinero a reservar por ese tramo, según la tabla fija SBS que corresponde al `tipo_credito_sbs` y calificación. |

*Consolidación para el modelo (nivel crédito × mes):* para que el modelo ML reciba una sola fila por crédito, las garantías se resumen en `tiene_garantia_preferida`, `cobertura_total_pct` y `provision_actual_total` (suma de los tramos).

## 6. Apoyos recibidos anteriormente

| Dato | Qué significa |
|---|---|
| `es_reprogramado` | Si el crédito de cuotas mensuales cambió su cronograma (por ejemplo, la fecha de pago pasó del 23 al 30). |
| `es_renovado` | Si un crédito de cuota única (agrícola) fue renovado. **No es lo mismo que reprogramado.** |
| `es_refinanciado` | Si el crédito fue refinanciado (casos más complejos). |
| `en_periodo_gracia` | Si actualmente tiene un tiempo sin pagar cuotas. |
| `num_reprogramaciones` | Cuántas veces se ha reprogramado. |
| `modalidad_apoyo` | Si el apoyo fue general (norma masiva de la SBS) o por evaluación individual. |
| `fecha_ultimo_apoyo` | Cuándo recibió el último apoyo (clave para estimar en cuánto tiempo podría volver a caer en crítico). |

## 7. Comportamiento de pago (corte mensual)

| Dato | Qué significa |
|---|---|
| `periodo_corte` | Año y mes del cierre en formato **`YYYY-MM`** (ej. `2026-10`). **Llave temporal para cruzar con el clima.** |
| `saldo_cierre_mes` | Saldo capital del crédito al cierre de ese `periodo_corte` (necesario históricamente para evitar *data leakage*). |
| `monto_cuota_exigible` | La cuota que le tocaba pagar ese mes (`0` en meses sin vencimiento para créditos de `cuota_unica`). |
| `monto_pagado_mes` | Lo que realmente pagó ese mes. |
| `pago_parcial_flag` | Marca si pagó solo una parte de la cuota; es una señal temprana de falta de liquidez. |
| `dias_atraso` | Días de retraso al cierre del mes (puede ser negativo si pagó adelantado, ej. `-8`). En normativa SBS micro/pequeña empresa, `<= 8` días es Normal; la mora contable se reporta desde `> 30` días. |
| `calificacion_sbs` | Categoría interna actual: `normal`, `cpp`, `deficiente`, `dudoso` o `perdida`. |
| `provision_actual` | Provisión contable actual del crédito al cierre (suma de `provision_por_tramo` con tasas fijas). |

## 8. Ingresos y endeudamiento

> Los datos de ingreso se toman **al momento del desembolso** y no se actualizan solos; solo cuando el cliente vuelve a pedir un crédito o un beneficio, o cuando el asesor los registra en una visita.

| Dato | Qué significa |
|---|---|
| `ingreso_mensual_est` | Ventas o ingresos estimados al evaluar el crédito. |
| `excedente_neto_mensual` | Dinero que le queda después de los gastos del negocio y del hogar. |
| `fecha_evaluacion_ingreso` | Cuándo fue la última vez que el asesor estimó sus ingresos. |
| `num_entidades_sf_desembolso` | En cuántas entidades financieras tenía deudas cuando se le dio el crédito. |
| `num_entidades_sf_actual` | En cuántas entidades tiene deudas hoy. Si pasó de 2 a 5, es señal de sobreendeudamiento. |
| `deuda_total_sf` | Total que debe en todo el sistema financiero (incluida la Caja). |
| `cuota_total_sf_est` | Suma **estimada** de lo que paga cada mes en todas sus deudas. |
| `deuda_vencida_sf` | Monto vencido que tiene en otras entidades (activa alineamiento SBS). |
| `incremento_deuda_sf_3m` | Cuánto aumentó su deuda en el sistema financiero en 3 meses. Indica que tomó nuevo crédito para sostenerse. |
| `calificacion_externa` | La peor calificación que tiene en el sistema financiero (`normal`, `cpp`, `deficiente`, `dudoso` o `perdida`). |

## 9. Variables del clima e interacción (cruce desde `informe_datos_dataset.md`)

> Estas columnas se unen automáticamente por `(ubigeo_negocio = ubigeo, periodo_corte = periodo)` desde el Modelo 1 climático y el dataset de clima.

| Dato | Qué significa |
|---|---|
| `prob_emergencia_climatica` | Probabilidad de emergencia por lluvias en el distrito (salida del Modelo 1). |
| `distrito_critico_clima` | Nivel/bandera de criticidad climática del distrito (ej. distrito crítico por FEN). |
| `lluvia_anom_lag1_mm` | Anomalía de lluvia del mes anterior (`t-1`) en el distrito. |
| `lluvia_3m_mm` | Lluvia acumulada en los últimos 3 meses en el distrito (clave para campañas agrícolas de cuota única). |
| `icen_lag1` / `nino_costero` | Índice de El Niño (`t-1`) y bandera de fenómeno El Niño activo. |
| `inund_riesgo_nivel` / `mm_riesgo_nivel` | Nivel de riesgo estructural del distrito por inundación y huaicos/deslizamientos (1 a 5, CENEPRED). |
| `vias_km` | Longitud de vías expuestas en el distrito (riesgo de aislamiento). |
| `inter_clima_rubro_lluvia` | Interacción: `prob_emergencia_climatica × sensibilidad_lluvia_inund`. |
| `inter_huaico_rubro_vias` | Interacción: `mm_riesgo_nivel × sensibilidad_bloqueo_vias`. |

## 10. Datos calculados (derivados reproducibles en cartera real y sintética)

> Todas estas variables se calculan de la misma forma tanto en datos sintéticos como en la cartera real de Caja Trujillo.

| Dato | Qué significa |
|---|---|
| `antiguedad_negocio_meses` | Meses que lleva el negocio funcionando al corte. |
| `antiguedad_cliente_meses` | Meses desde su primer desembolso con la Caja al corte. |
| `avance_credito_pct` | Porcentaje del crédito ya pagado. |
| `meses_para_vencimiento` | Meses faltantes hasta `fecha_vencimiento` (crítico para créditos agrícolas de `cuota_unica`). |
| `meses_desde_apoyo` | Meses desde su último apoyo (`fecha_ultimo_apoyo`); ayuda a proyectar tiempo de recaída en refinanciados/reprogramados. |
| `dias_atraso_max_3m` / `dias_atraso_max_6m` | Mayor atraso que tuvo en los últimos 3 y 6 meses. |
| `ratio_pago_mes` | Qué proporción de la cuota pagó (`monto_pagado_mes ÷ monto_cuota_exigible`). |
| `pagos_parciales_3m` | Cuántas veces pagó solo una parte en los últimos 3 meses. |
| `calificacion_sbs_num` | La calificación actual convertida a número (0 normal … 4 pérdida). |
| `meses_desde_eval_ingreso` | Qué tan antiguo es el dato de ingresos (`periodo_corte - fecha_evaluacion_ingreso`). |
| `ratio_cuota_ingreso_sf` | Qué parte de su último ingreso conocido se va en cuotas estimadas del sistema financiero. |
| `sobreendeudado_flag` | Marca si destina más de 40% de su ingreso a cuotas o tiene deudas en 4 o más entidades. |
| `tiene_vencido_sf` | Marca si tiene deudas vencidas en otras entidades. |
| `aumento_entidades` | Diferencia entre entidades actuales y las del desembolso. |
| `tuvo_intervencion_prev_3m` | `1` si recibió alerta/visita/reprogramación en los últimos 3 meses (evita confundir al modelo si el atraso bajó a `0` por apoyo). |

*(Nota: la caída de ingresos no se mide directamente mes a mes porque el ingreso no se actualiza; en ambos entornos —sintético y real— se infiere con señales indirectas: `pagos_parciales_3m`, `incremento_deuda_sf_3m`, `aumento_entidades` y la exposición climática del rubro).*

## 11. Lo que el modelo predice y lo que calcula el sistema (KPIs del owner)

### A. Salida del Modelo 2 (ML / Proyección de escenario)
| Dato | Qué significa |
|---|---|
| `dias_atraso_proyectado` | Días de atraso que se proyecta alcanzará el crédito en el horizonte configurable `H` (ej. 3 o 6 meses). En simulación sobre data sintética se estima como `max(0, dias_atraso_actual + 30 × H × f)`, donde `f` (`0..1`) combina la `criticidad_climatica` del distrito con la vulnerabilidad del cliente; con historial real lo predice el Modelo 2 ML. |
| `prob_deterioro` | Probabilidad de que el crédito caiga en deterioro temprano (`> 8` o `> 30` días según horizonte). |

### B. Cálculo financiero determinístico (Tablas SBS — fuera del ML)
Se calcula para **toda la cartera** y luego se filtra por clientes críticos o zonas críticas, siguiendo el marco normativo vigente:
- **Resolución SBS N° 11356-2008:** tablas de clasificación por días de atraso según `tipo_credito_sbs` y las **4 tablas de tasas fijas de provisión**, **sin provisión procíclica**.
- **Resolución SBS N° 02368-2023 (modificatoria):** define `Mediana Empresa` por ventas anuales `>= S/ 5 millones` (reclasificando por debajo a `Pequeña Empresa`) y habilita el uso de **información transaccional** (billeteras digitales/POS) para evaluar MYPE (respalda la evidencia digital Nivel 2).

#### Reglas exactas de clasificación por días de atraso (`clasificacion_cartera.png`)
| Categoría | Corporativos, Gran y Mediana Empresa | Pequeña, Microempresa y Consumo | Hipotecarios para Vivienda |
|---|---|---|---|
| `normal` | Puntual y análisis financiero | `<= 8` días | `<= 30` días |
| `cpp` | Hasta 60 días y análisis financiero | `9 – 30` días | `31 – 60` días |
| `deficiente` | `61 – 120` días y análisis financiero | `31 – 60` días | `61 – 120` días |
| `dudoso` | `121 – 365` días y análisis financiero | `61 – 120` días | `121 – 365` días |
| `perdida` | `> 365` días y análisis financiero | `> 120` días | `> 365` días |

#### Tasas fijas de provisión (`tabla_provisiones.png`, sin componente procíclico)
- **Categoría `normal` (tasa fija sobre `saldo_capital`):** `0,70%` para Corporativos, Grandes Empresas e Hipotecarios; `1,00%` para Medianas, Pequeñas, Microempresas y Consumo (Revolvente y No Revolvente).
- **Categoría mayor a `normal` (por tramo de garantía):**

| Categoría | Tabla 1: Sin Garantías | Tabla 2: Preferidas* | Tabla 3: Muy Rápida Realización* | Tabla 4: Autoliquidables |
|---|---|---|---|---|
| `cpp` | `5,00%` | `2,50%` | `1,25%` | `1,00%` |
| `deficiente` | `25,00%` | `12,50%` | `6,25%` | `1,00%` |
| `dudoso` | `60,00%` | `30,00%` | `15,00%` | `1,00%` |
| `perdida` | `100,00%` | `60,00%` | `30,00%` | `1,00%` |

*\*Restricción normativa para Consumo:* Tabla 2 y Tabla 3 no aplican a Consumo general; en Consumo Revolvente solo aplica Tabla 2 si es **Pignoraticio**, y en Consumo No Revolvente solo aplica Tabla 3 si es **elegible por Planilla** (en otro caso pasan a Tabla 1).

#### Tabla de salida esperada para Caja Trujillo (`logica_esperada_tablas.png`)
| Columna de salida | Qué significa / Cálculo |
|---|---|
| `cliente_id` (o Nombre Cliente) | Identificador del cliente unificado. |
| `calificacion_proyectada` (`Categorías de riesgo`) | Categoría futura obtenida de `dias_atraso_proyectado` + `tipo_credito_sbs`. |
| `tipo_credito_sbs` (`Tipo de crédito`) | Tipología regulatoria SBS del crédito. |
| `saldo_capital` (`SK`) | Saldo capital vigente al corte. |
| `tipos_garantia_tramos` (`a, b, c, d`) | Prorrateo del `SK` entre los 4 tramos (`a + b + c + d = SK`). |
| `dias_atraso_proyectado` (`Días de atraso`) | Días proyectados al horizonte `H`. |
| `criticidad_climatica` (`Criticidad climática`) | Salida del Modelo 1 climático (ej. `Crítico`, `Alto`, `Moderado`, `Bajo`). |
| `provision_proyectada` (`Provisión requerida`) | Suma de `saldo_asignado × tasa_fija_sbs` de los 4 tramos con la calificación proyectada. |
| `provision_actual` (`Provisión`) | Provisión actual (`tasa_fija_actual × SK`). |
| `gasto_provisiones_impacto` (`Gastos provisionales`) | **KPI financiero principal:** `provision_proyectada - provision_actual`. |
| `nueva_mora_30d` / `ranking_pareto_gasto` | **KPIs adicionales:** `SK` de clientes hoy al día que pasan a `> 30` días proyectados, y ordenamiento Pareto (80/20) por `gasto_provisiones_impacto`. |

## 12. Lo que CAUCE genera en operación (salidas de gestión)

| Dato | Qué significa |
|---|---|
| `intervencion_id` | Código de cada acción; coincide con el ID de la plataforma de la Caja para ubicar al cliente. |
| `fecha_alerta` | Cuándo se generó la alerta. |
| `nivel_riesgo_asignado` | Color de la alerta: `verde`, `amarillo`, `naranja` o `rojo` (derivado de `prob_deterioro` + criticidad climática + `gasto_provisiones_impacto`). |
| `nivel_verificacion` | Cómo se confirmó la afectación: `1` remota, `2` con evidencia digital, `3` con visita. |
| `tipo_accion` | Qué se hizo: `contacto_preventivo`, `visita`, `reprogramacion`, `renovacion` o `refinanciacion`. |
| `tiene_evidencia_digital` | Si hay fotos o cuaderno de ventas. **Funcionalidad nueva propuesta:** hoy el asesor sube fotos solo en admisión, no en seguimiento. |
| `estado_negocio` | Evaluación del asesor: `operativo`, `afectado_parcial` o `paralizado`. |
| `compromiso_pago_fecha` | Fecha en que el cliente se comprometió a pagar. |
| `resultado` | Cómo terminó: `pendiente`, `efectiva`, `recaida` o `sin_contacto`. |

## 13. Datos que NO se usan

DNI, RUC, nombres y dirección escrita permanecen solo en el sistema de la Caja y **nunca** entran al análisis ni al modelo.

## 14. Gobierno, trazabilidad y validación del modelo (Resolución SBS N° 00053-2023)

En cumplimiento del *Reglamento de Gestión de Riesgos de Modelo* (Res. SBS N° 00053-2023 y su modificatoria Res. SBS N° 03421-2023), cada predicción generada por CAUCE debe conservar trazabilidad y soporte de seguimiento:

| Requisito / Dato | Qué asegura en CAUCE |
|---|---|
| `modelo_version_id` / `dataset_version_id` | Inventario y versionado exacto de qué modelo y qué corte de datos generó cada pronóstico (`model_registry` / `dataset_versions`). |
| `fecha_prediccion` / `horizonte_meses` | Registro del momento del pronóstico y su horizonte (ej. 3 o 6 meses) para auditoría y *backtesting*. |
| `factores_explicativos` | Explicabilidad de las variables que explican el riesgo (clima, rubro, atrasos, endeudamiento) para revisión humana del asesor y Riesgos. |
| **Documentación de supuestos y limitaciones** | Dejar explícitos los supuestos del negocio (ingresos del desembolso, créditos de `cuota_unica`, datos sintéticos vs. cartera real y equivalencia de distritos HDX). |
| **Seguimiento continuo (*backtesting*)** | Comparación periódica entre `dias_atraso_proyectado` / `calificacion_proyectada` y los `dias_atraso` reales observados al cumplirse el horizonte (incluyendo recaídas tras reprogramación). |

---

## Pendientes por confirmar con el owner

- Si `monto_cuota_exigible` incluye capital e intereses o solo intereses.
- Si la Caja registra `fecha_ultimo_apoyo` en su core actual.
- Horizonte exacto de proyección para el cálculo de provisiones y mora (3 meses vs. 6 meses).
- Cómo se identifican en la cartera real los incrementos recientes de deuda/créditos nuevos en otras entidades (`incremento_deuda_sf_3m`).
