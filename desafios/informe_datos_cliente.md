## Informe de datos del cliente y cartera crediticia (propuesta)

No se cuenta aún con un extracto real de Caja Trujillo, por lo que este documento mapea la estructura de datos que manejaría la plataforma **CAUCE** para los clientes y sus créditos, alineada a `CAUCE.md`, `CAUCE_modulos.md` y el marco normativo de la **SBS** (Reglamento de Evaluación y Clasificación del Deudor y Exigencia de Provisiones).

El objetivo es que esta información se cruce directamente con el dataset climático (`informe_datos_dataset.md`) mediante el **código de distrito (`ubigeo`, 6 dígitos)** y el **mes (`periodo`, `YYYY-MM`)** para alimentar el modelo predictivo de deterioro crediticio.

---

### 1. Entidades principales en la base de datos (modelo operacional)

Para soportar la operación diaria de asesores y gerentes, el cumplimiento normativo SBS y la generación del dataset de entrenamiento, los datos del cliente se organizan en **7 entidades** (6 tablas de cartera/operación + 1 catálogo de sensibilidad climática por rubro):

```mermaid
erDiagram
  AGENCIAS_ASESORES ||--o{ CLIENTES : "gestiona"
  CATALOGO_RUBROS ||--o{ CLIENTES : "clasifica sensibilidad"
  CLIENTES ||--o{ CREDITOS : "tiene"
  CREDITOS ||--o{ HISTORIAL_PAGOS_MENSUAL : "registra (mensual)"
  CLIENTES ||--o{ ENDEUDAMIENTO_EXTERNO : "reporta (mensual)"
  CREDITOS ||--o{ INTERVENCIONES_CAUCE : "recibe"
  CLIENTES }o--|| DISTRITOS_CLIMA : "ubigeo + periodo"
```

#### 1.1. `clientes`: perfil del cliente, ubicación y rubro (persona o empresa)

Un registro por cliente (persona natural con/sin negocio o persona jurídica). Captura tanto el **rubro económico** donde opera o trabaja como su ubicación (`ubigeo`) para el cruce climático.

| **Columna** | **Tipo de dato** | **Descripción** | **Restricción / Notas** |
| :--- | :--- | :--- | :--- |
| `cliente_id` | `uuid` | Identificador único del cliente | PK (anonimizado para ML; sin DNI/RUC en ML) |
| `tipo_persona` | `varchar(20)` | Natural o Jurídica | `natural_con_negocio`, `natural_dependiente`, `juridica` |
| `fuente_ingreso_persona` | `varchar(30)` | Origen principal de ingresos (clave para personas) | `negocio_propio`, `dependiente_privado`, `dependiente_publico`, `oficio_independiente` |
| `ciiu_codigo` | `varchar(10)` | Código de actividad económica (CIIU) | Estándar INEI/SUNAT (si es dependiente, CIIU del empleador/rubro) |
| `sector_economico` | `varchar(40)` | Macrosector económico | `agricultura`, `comercio`, `transporte`, `servicios`, `manufactura`, `construccion` |
| `rubro_actividad` | `varchar(60)` | **Rubro o giro específico** (persona o empresa) | FK → `catalogo_rubros` (ej. `bodega_abarrotes`, `restaurante`, `transporte_carga`, `cultivo_arroz`, `asalariado_agroindustria`) |
| `segmento_comercial` | `varchar(30)` | Segmento comercial interno de Caja Trujillo | `microempresa`, `pequena_empresa`, `consumo` |
| `ubigeo` | `char(6)` | **Código de distrito (6 dígitos)** | **Llave de cruce con clima e INDECI/CENEPRED** |
| `latitud` | `numeric(9,6)` | Latitud del negocio o domicilio | Opcional; permite cruce fino con zonas críticas |
| `longitud` | `numeric(9,6)` | Longitud del negocio o domicilio | Opcional |
| `antiguedad_negocio_meses` | `integer` | Meses en la actividad o empleo actual | `>= 0` |
| `antiguedad_cliente_meses` | `integer` | Meses como cliente de Caja Trujillo | `>= 0` |
| `canal_contacto` | `varchar(20)` | Canal preferido para avisos preventivos | `whatsapp`, `sms`, `llamada` |
| `agencia_id` | `uuid` | Agencia asignada | FK → `agencias_asesores` |
| `asesor_id` | `uuid` | Asesor de negocios responsable | FK → `agencias_asesores` |
| `created_at` | `timestamptz` | Fecha de registro | Auditoría |

#### 1.2. `catalogo_rubros`: sensibilidad climática por rubro económico

Permite diferenciar que dos negocios del mismo distrito o del mismo macrosector (`comercio` vs. `transporte`) no sufren igual ante lluvias, huaicos o bloqueos de carreteras.

| **Columna** | **Tipo de dato** | **Descripción** | **Restricción / Notas** |
| :--- | :--- | :--- | :--- |
| `rubro_actividad` | `varchar(60)` | Identificador del rubro o giro | PK |
| `sector_economico` | `varchar(40)` | Macrosector al que pertenece | |
| `sensibilidad_lluvia_inund` | `smallint` | Exposición física directa a lluvias/inundación (1 a 5) | Ej. puesto en mercado abierto = 5; farmacia = 2 |
| `sensibilidad_bloqueo_vias` | `smallint` | Dependencia de transporte/abastecimiento por vías (1 a 5) | Ej. transporte de carga / restaurante = 5 |
| `sensibilidad_sequia` | `smallint` | Sensibilidad a déficit hídrico (1 a 5) | Ej. agricultura de secano = 5 |
| `dependencia_climatica_max` | `smallint` | Máxima sensibilidad climática del rubro (1 a 5) | Resumen estructural del rubro |

#### 1.3. `creditos`: operaciones crediticias, garantías y estado SBS

Un cliente puede tener uno o más créditos. Incluye la clasificación regulatoria SBS, las garantías (necesarias para estimar provisiones) y el historial de apoyos.

| **Columna** | **Tipo de dato** | **Descripción** | **Restricción / Notas** |
| :--- | :--- | :--- | :--- |
| `credito_id` | `uuid` | Identificador único del crédito | PK |
| `cliente_id` | `uuid` | Cliente titular | FK → `clientes` |
| `tipo_credito_sbs` | `varchar(30)` | **Tipo de crédito según normativa SBS** | `microempresa`, `pequena_empresa`, `mediana_empresa`, `consumo_no_revolvente`, `consumo_revolvente`, `hipotecario` |
| `producto` | `varchar(40)` | Producto comercial interno | `capital_trabajo`, `activo_fijo`, `campana`, `personal` |
| `moneda` | `char(3)` | Moneda del crédito | `PEN`, `USD` |
| `monto_desembolsado` | `numeric(14,2)` | Monto original otorgado | `> 0` |
| `saldo_capital` | `numeric(14,2)` | Saldo vigente adeudado (exposición) | `>= 0` |
| `cuota_mensual` | `numeric(12,2)` | Cuota pactada mensual | `>= 0` |
| `tasa_interes_tea` | `numeric(6,4)` | Tasa efectiva anual | Ej. `0.2850` |
| `plazo_meses` | `integer` | Plazo total en meses | `> 0` |
| `cuotas_pagadas` | `integer` | Número de cuotas canceladas | `>= 0` |
| `tipo_garantia_sbs` | `varchar(25)` | **Cobertura de garantía según SBS** | `sin_garantia`, `preferida`, `muy_rapida_realizacion`, `autoliquidable` (define tasa de provisión) |
| `valor_garantia` | `numeric(14,2)` | Valor de realización de la garantía | `>= 0` |
| `fecha_desembolso` | `date` | Fecha de inicio del crédito | |
| `fecha_vencimiento` | `date` | Fecha de fin programada | |
| `estado_credito` | `varchar(25)` | Estado operativo actual | `vigente`, `vencido`, `judicial`, `cancelado`, `castigado` |
| `es_reprogramado` | `boolean` | Si recibió reprogramación | `true` / `false` |
| `es_refinanciado` | `boolean` | Si fue refinanciado | `true` / `false` |
| `en_periodo_gracia` | `boolean` | Si goza de periodo de gracia activo | `true` / `false` |
| `num_reprogramaciones` | `smallint` | Conteo acumulado de reprogramaciones del crédito | `>= 0`; controla elegibilidad SBS |
| `modalidad_apoyo` | `varchar(20)` | Modalidad normativa del último apoyo | `ninguno`, `general_sbs`, `evaluacion_individual` |
| `fecha_ultimo_apoyo` | `date` | Fecha de última reprogramación/refinanciación | Nullable; clave para detectar recaídas |

#### 1.4. `historial_pagos_mensual`: comportamiento de pago, capacidad de pago y provisiones

Fotografía mensual por **crédito × mes (`periodo`)**. Registra los pagos, el atraso, la capacidad de pago estimada del negocio y la provisión contable SBS.

| **Columna** | **Tipo de dato** | **Descripción** | **Restricción / Notas** |
| :--- | :--- | :--- | :--- |
| `credito_id` | `uuid` | Crédito evaluado | PK compuesta, FK → `creditos` |
| `periodo` | `char(7)` | **Año y mes (`YYYY-MM`)** | **PK compuesta; llave de cruce con clima** |
| `saldo_cierre_mes` | `numeric(14,2)` | Saldo capital al cierre del mes | `>= 0` |
| `monto_exigible_mes` | `numeric(12,2)` | Cuota que correspondía pagar en el mes | `>= 0` |
| `monto_pagado_mes` | `numeric(12,2)` | Monto efectivamente pagado en el mes | `>= 0` |
| `pago_parcial_flag` | `boolean` | `1` si pagó menos del exigible (>0 y <100%) | Señal temprana de iliquidez |
| `dias_atraso` | `integer` | Días de atraso al cierre del mes | `>= 0` |
| `ventas_mensuales_est` | `numeric(14,2)` | **Ventas o ingreso bruto mensual estimado** | Evaluación de capacidad de pago MYPE/persona |
| `excedente_neto_mensual` | `numeric(14,2)` | **Flujo neto disponible tras gastos del negocio/hogar** | Base SBS para evaluar cuota sostenible |
| `calificacion_sbs` | `varchar(15)` | Categoría crediticia SBS al cierre | `normal`, `cpp`, `deficiente`, `dudoso`, `perdida` |
| `provision_estimada` | `numeric(14,2)` | Provisión contable SBS al cierre | Calculada según categoría, tipo de crédito y garantía |

#### 1.5. `endeudamiento_externo`: señales de sobreendeudamiento y alineamiento SBS (RCD)

Registra la evolución del cliente en el sistema financiero (Reporte Crediticio de Deudores) para detectar nuevos préstamos por iliquidez y aplicar el **alineamiento de calificación SBS**.

| **Columna** | **Tipo de dato** | **Descripción** | **Restricción / Notas** |
| :--- | :--- | :--- | :--- |
| `cliente_id` | `uuid` | Cliente evaluado | PK compuesta, FK → `clientes` |
| `periodo` | `char(7)` | Año y mes (`YYYY-MM`) | PK compuesta |
| `num_entidades_sf` | `integer` | Número de entidades donde tiene deuda | `>= 0` |
| `deuda_total_sf` | `numeric(14,2)` | Deuda total en el sistema financiero | `>= 0` |
| `deuda_vencida_sf` | `numeric(14,2)` | Saldo vencido/judicial en otras entidades | `>= 0`; activa alineamiento SBS |
| `nuevos_creditos_3m` | `integer` | Créditos nuevos tomados en últimos 3 meses | Señal de sobreendeudamiento |
| `peor_calificacion_sf` | `varchar(15)` | Peor calificación en el sistema financiero | `normal`, `cpp`, `deficiente`, `dudoso`, `perdida` |

#### 1.6. `intervenciones_cauce`: acciones preventivas, verificación y evidencias

Soporta el flujo operativo del asesor (`CAUCE_modulos.md`, módulos 4 y 5) y la verificación en 3 niveles (`CAUCE.md`).

| **Columna** | **Tipo de dato** | **Descripción** | **Restricción / Notas** |
| :--- | :--- | :--- | :--- |
| `intervencion_id` | `uuid` | Identificador de la intervención | PK |
| `cliente_id` | `uuid` | Cliente atendido | FK → `clientes` |
| `credito_id` | `uuid` | Crédito asociado (si aplica) | FK → `creditos` |
| `asesor_id` | `uuid` | Asesor que ejecuta la acción | FK → `agencias_asesores` |
| `fecha_alerta` | `timestamptz` | Cuándo se generó la alerta | |
| `nivel_riesgo_asignado` | `varchar(10)` | Nivel al momento de la alerta | `verde`, `amarillo`, `naranja`, `rojo` |
| `nivel_verificacion` | `smallint` | Nivel de verificación CAUCE (1, 2 o 3) | `1` remota, `2` evidencia digital, `3` visita presencial |
| `tipo_accion` | `varchar(30)` | Acción aplicada | `contacto_preventivo`, `visita`, `reprogramacion`, `refinanciacion` |
| `tiene_evidencia_digital` | `boolean` | Si adjuntó fotos, videos o cuaderno de ventas | Nivel 2 |
| `estado_negocio` | `varchar(20)` | Evaluación cualitativa del asesor | `operativo`, `afectado_parcial`, `paralizado` |
| `compromiso_pago_fecha` | `date` | Fecha comprometida por el cliente | Nullable |
| `resultado` | `varchar(25)` | Desenlace de la intervención | `pendiente`, `efectiva`, `recaida`, `sin_contacto` |

#### 1.7. `agencias_asesores`: estructura comercial y territorial

| **Columna** | **Tipo de dato** | **Descripción** | **Restricción / Notas** |
| :--- | :--- | :--- | :--- |
| `asesor_id` | `uuid` | Identificador del asesor | PK |
| `agencia_id` | `uuid` | Identificador de la agencia | |
| `agencia_nombre` | `varchar(80)` | Nombre de la agencia (ej. Trujillo Centro) | |
| `ubigeo_agencia` | `char(6)` | Distrito donde opera la agencia | |

---

### 2. Cómo se asocian los datos del cliente con los datos del clima

La integración sigue una **arquitectura en 2 etapas** que conecta ambos dominios sin perder trazabilidad:

1. **Llave geográfica y temporal exacta**:
   - Todo cliente tiene un `ubigeo` (6 dígitos) y un historial mensual por `periodo` (`YYYY-MM`).
   - El dataset climático (`informe_datos_dataset.md`) entrega una fila por `(ubigeo, periodo)`.
   - La unión es un `LEFT JOIN` determinístico de **`(credito × periodo)` → `(ubigeo × periodo)`**.

2. **Conexión entre ambos modelos**:
   - **Modelo 1 (Climático — ya mapeado en `informe_datos_dataset.md`)**: a nivel `ubigeo × periodo`, predice `prob_emergencia_lluvias` usando lluvias (SENAMHI), El Niño (ENFEN), historial de emergencias (INDECI) y riesgo estructural (CENEPRED).
   - **Modelo 2 (Crediticio-Climático — este mapeo)**: a nivel `credito × periodo`, combina esa exposición climática con el **rubro**, **capacidad de pago**, **comportamiento de pagos**, **endeudamiento** y **garantías/SBS** del cliente para predecir la **probabilidad de deterioro crediticio temprano**.

```
[Clima: ubigeo × periodo] ──(prob_emergencia, lluvia_anom, icen, riesgo CENEPRED, vias_km)──┐
                                                                                            ├──▶ [Modelo 2: Riesgo del cliente]
[Cliente: credito × periodo] ──(rubro/sensibilidad, pagos, excedente, deuda SF, apoyos SBS)─┘
```

---

### 3. Variable objetivo (`Y`) alineada a la propuesta de CAUCE

De acuerdo con `CAUCE.md` y `CAUCE_modulos.md`, la variable objetivo que mejor representa la propuesta es:

- **Objetivo principal (`deterioro_60d`, binaria `0/1`)**: indica si el crédito presenta **deterioro temprano dentro de los próximos 60 días** posteriores al periodo `t` (alcanza `dias_atraso > 8` o emigra de calificación SBS `Normal` hacia `CPP` o peor en `t+1` o `t+2`).
  - *Complemento operativo*: se puede entrenar una variante a 30 días (`deterioro_30d`) para alertas inmediatas.
- **¿Por qué esta y no mora > 90 días o los 4 colores directamente?**
  - CAUCE es una plataforma **preventiva**: el asesor necesita la alerta **antes** de que el cliente entre en mora severa o castigo.
  - Los **4 niveles de afectación (verde, amarillo, naranja, rojo)** son una **capa de decisión posterior** que combina:
    1. La probabilidad predicha por el modelo ($\hat{p}$ de `deterioro_60d`),
    2. La exposición climática del distrito y sensibilidad del rubro, y
    3. El impacto financiero (`saldo_capital` y `provision_estimada`).

---

### 4. Dataset analítico de entrenamiento combinado (cliente × mes)

Equivalente directo de la tabla de 59 columnas de `informe_datos_dataset.md`, a granularidad **`credito_id × periodo`** listo para entrenar el modelo conjunto.

| **#** | **Columna** | **Qué significa** | **Tipo (Python/SQL)** | **Rol** | **Fuente** |
| :--- | :--- | :--- | :--- | :--- | :--- |
| 1 | `credito_id` | Identificador del crédito | `string` (`uuid`) | ID | `creditos` |
| 2 | `cliente_id` | Identificador del cliente | `string` (`uuid`) | ID | `clientes` |
| 3 | `ubigeo` | Código del distrito (6 dígitos) | `string` (`char(6)`) | ID / Llave cruce | `clientes` |
| 4 | `periodo` | Año y mes (`YYYY-MM`) | `string` (`char(7)`) | ID / Llave cruce | Calculado |
| 5 | `split` | Partición `train` / `val` / `test` agrupada por `cliente_id` | `string` | ID | Calculado |
| 6 | **`deterioro_60d`** | **1 = cae en atraso (>8 días) o empeora calificación SBS en `t+1` o `t+2`; 0 = se mantiene sano** | **`int8`** | **Objetivo (Y)** | **Calculado (`historial_pagos`)** |
| 7 | `tipo_persona` | Natural con negocio / dependiente / jurídica | `category` | Entrada | `clientes` |
| 8 | `fuente_ingreso_persona` | Negocio propio, dependiente, oficio | `category` | Entrada | `clientes` |
| 9 | `sector_economico` | Macrosector (`agricultura`, `comercio`, etc.) | `category` | Entrada | `clientes` |
| 10 | `rubro_actividad` | Rubro/giro específico (ej. `bodega_abarrotes`, `transporte_carga`) | `category` | Entrada | `clientes` |
| 11 | `sensibilidad_lluvia_inund` | Sensibilidad del rubro a lluvias/inundación (1 a 5) | `int8` | Entrada | `catalogo_rubros` |
| 12 | `sensibilidad_bloqueo_vias` | Sensibilidad del rubro a bloqueo de carreteras (1 a 5) | `int8` | Entrada | `catalogo_rubros` |
| 13 | `tipo_credito_sbs` | Categoría regulatoria SBS (`microempresa`, `consumo_no_revolvente`, etc.) | `category` | Entrada | `creditos` |
| 14 | `antiguedad_negocio_meses` | Meses en la actividad o empleo | `int32` | Entrada | `clientes` |
| 15 | `antiguedad_cliente_meses` | Meses como cliente de Caja Trujillo | `int32` | Entrada | `clientes` |
| 16 | `saldo_capital` | Saldo adeudado al cierre del mes `t` | `float64` | Entrada | `historial_pagos` |
| 17 | `ratio_cuota_excedente` | `cuota_mensual / excedente_neto_mensual` (carga financiera SBS) | `float32` | Entrada | Calculado (`creditos` + `historial_pagos`) |
| 18 | `avance_credito_pct` | Porcentaje de cuotas pagadas (`cuotas_pagadas / plazo_meses`) | `float32` | Entrada | Calculado (`creditos`) |
| 19 | `tiene_garantia_preferida` | 1 si cuenta con garantía preferida/autoliquidable SBS | `int8` | Entrada | `creditos` |
| 20 | `cobertura_garantia_pct` | `valor_garantia / saldo_capital` | `float32` | Entrada | Calculado (`creditos`) |
| 21 | `es_reprogramado` | 1 si el crédito fue reprogramado previamente | `int8` | Entrada | `creditos` |
| 22 | `es_refinanciado` | 1 si el crédito fue refinanciado previamente | `int8` | Entrada | `creditos` |
| 23 | `num_reprogramaciones` | Número acumulado de reprogramaciones | `int8` | Entrada | `creditos` |
| 24 | `meses_desde_apoyo` | Meses desde la última reprogramación/refinanciación (vigila recaídas) | `int16` | Entrada | Calculado (`creditos`) |
| 25 | `dias_atraso_t` | Días de atraso al cierre del mes `t` | `int16` | Entrada | `historial_pagos` |
| 26 | `dias_atraso_max_3m` | Máximo de días de atraso en últimos 3 meses | `int16` | Entrada | Calculado (`historial_pagos`) |
| 27 | `dias_atraso_max_6m` | Máximo de días de atraso en últimos 6 meses | `int16` | Entrada | Calculado (`historial_pagos`) |
| 28 | `ratio_pago_mes` | `monto_pagado_mes / monto_exigible_mes` | `float32` | Entrada | Calculado (`historial_pagos`) |
| 29 | `pagos_parciales_3m` | Meses con pago parcial en últimos 3 meses | `int8` | Entrada | Calculado (`historial_pagos`) |
| 30 | `calificacion_sbs_num` | Calificación SBS codificada (0=Normal, 1=CPP, 2=Def, 3=Dud, 4=Per) | `int8` | Entrada | `historial_pagos` |
| 31 | `num_entidades_sf` | Entidades con deuda en el sistema financiero | `int16` | Entrada | `endeudamiento_externo` |
| 32 | `nuevos_creditos_3m` | Créditos nuevos tomados fuera en últimos 3 meses | `int8` | Entrada | `endeudamiento_externo` |
| 33 | `ratio_deuda_sf_caja` | `deuda_total_sf / saldo_capital` | `float32` | Entrada | Calculado |
| 34 | `tiene_vencido_sf` | 1 si `deuda_vencida_sf > 0` (riesgo de alineamiento SBS) | `int8` | Entrada | `endeudamiento_externo` |
| 35 | `tuvo_intervencion_prev_3m` | 1 si recibió alerta/visita CAUCE en últimos 3 meses | `int8` | Entrada | `intervenciones_cauce` |
| 36 | `prob_emergencia_climatica` | Probabilidad de emergencia predicha por Modelo 1 | `float32` | Entrada (Clima) | Modelo 1 / `informe_datos_dataset` |
| 37 | `lluvia_anom_lag1_mm` | Anomalía de lluvia del mes `t-1` en el distrito | `float32` | Entrada (Clima) | SENAMHI + HDX |
| 38 | `lluvia_3m_mm` | Lluvia acumulada de los últimos 3 meses en el distrito | `float32` | Entrada (Clima) | SENAMHI + HDX |
| 39 | `icen_lag1` | Índice de El Niño del mes `t-1` | `float32` | Entrada (Clima) | ENFEN |
| 40 | `nino_costero` | 1 si hay evento El Niño activo | `int8` | Entrada (Clima) | ENFEN |
| 41 | `inund_riesgo_nivel` | Nivel de riesgo de inundación del distrito (1 a 5) | `int8` | Entrada (Clima) | CENEPRED |
| 42 | `mm_riesgo_nivel` | Nivel de riesgo de huaicos/deslizamientos (1 a 5) | `int8` | Entrada (Clima) | CENEPRED |
| 43 | `vias_km` | Longitud de vías expuestas (riesgo de aislamiento) | `float32` | Entrada (Clima) | CENEPRED |
| 44 | `inter_clima_rubro_lluvia` | Interacción: `prob_emergencia_climatica × sensibilidad_lluvia_inund` | `float32` | Entrada (Cruce) | Calculado |
| 45 | `inter_huaico_rubro_vias` | Interacción: `mm_riesgo_nivel × sensibilidad_bloqueo_vias` | `float32` | Entrada (Cruce) | Calculado |

---

### 5. Reglas de limpieza y prevención de *data leakage* antes de entrenar

1. **Separación estricta de tiempos (sin *data leakage*)**: todas las variables de entrada (pagos, atrasos, endeudamiento y clima) se toman hasta el cierre del mes `t`, mientras que la variable objetivo (`deterioro_60d`) observa exclusivamente `t+1` y `t+2`. Las variables climáticas contemporáneas entran como **rezagos (`lag1`, `3m`) o salida del Modelo 1**.
2. **Estandarización de `ubigeo`**: validar que el distrito del cliente esté en formato de 6 dígitos (`char(6)`), manteniendo ceros a la izquierda (ej. `130101` para Trujillo) y usando la misma tabla de equivalencia de distritos nuevos que el módulo climático.
3. **Clientes con múltiples créditos**: al modelar por `credito_id × periodo`, el `split` (`train`/`val`/`test`) debe hacerse agrupando por `cliente_id` y por tiempo para evitar fuga de información entre créditos del mismo titular.
4. **Control de intervenciones pasadas**: si un cliente recibió reprogramación en `t` o `t+1`, su `dias_atraso` puede volver a `0` artificialmente aunque haya sufrido afectación. Se registra `tuvo_intervencion_prev_3m` y `num_reprogramaciones` para no confundir al modelo y monitorear recaídas.
5. **Privacidad y anonimización**: DNI, RUC, nombres y dirección textual permanecen únicamente en el core transaccional; nunca ingresan al dataset analítico ni al entrenamiento ML.
