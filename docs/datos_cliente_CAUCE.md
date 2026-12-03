# Datos del cliente que usa CAUCE (versión ajustada con las observaciones del owner)

Listado de los datos del cliente y su crédito que alimentan la plataforma, con una definición breve y entendible para cada uno.

> **Notas generales:**
> - Los datos se cruzan con el clima mediante el **distrito del negocio** y el **mes**.
> - Los datos personales (DNI, RUC, nombres y dirección) **no** se usan; el cliente se identifica con un código anónimo.
> - **Los ingresos solo se registran al momento del desembolso.** Después el cliente no vuelve a entregar información, salvo que pida otro crédito o un beneficio.
> - Un cliente puede tener **más de un crédito**, y un crédito puede tener **varias garantías**.

---

## 1. Perfil del cliente y su negocio

| Dato | Qué significa |
|---|---|
| `cliente_id` | Código anónimo que identifica al cliente (reemplaza al DNI/RUC en el análisis). |
| `tipo_persona` | Si es persona natural o persona jurídica. |
| `fuente_ingreso` | De dónde viene su dinero: negocio propio, empleo dependiente o trabajo independiente. Es distinto de si es persona natural o jurídica. |
| `ciiu_codigo` | Código oficial de la actividad económica del cliente. |
| `actividad_economica` | A qué se dedica exactamente (bodega, transporte de carga, cultivo de arroz, etc.). |
| `sector_economico` | Gran grupo al que pertenece la actividad: agricultura, comercio, transporte, servicios, etc. |
| `segmento_comercial` | Tipo de cliente según la Caja: micro, pequeña, consumo, hipotecario o corporativo. Es el mismo dato que el tipo de crédito. |
| `ubigeo_negocio` | Distrito donde funciona el negocio o trabaja el cliente. Es la llave para cruzar con el clima. |
| `ubigeo_domicilio` | Distrito donde vive el cliente; sirve si su casa y su negocio están en zonas distintas. |
| `latitud` / `longitud` | Ubicación exacta del negocio en el mapa (opcional). |
| `tipo_local` | Dónde opera: local propio, alquilado, puesto de mercado, ambulante o sin local. |
| `num_trabajadores` | Cuántas personas trabajan en el negocio. |
| `fecha_inicio_actividad` | Desde cuándo tiene su negocio o empleo actual. |
| `fecha_primer_desembolso` | Fecha de su primer desembolso con Caja Trujillo; marca desde cuándo es cliente. |
| `canal_contacto` | Por dónde se puede contactar al cliente (WhatsApp, SMS o llamada). Es información para el asesor: **quien se comunica con el cliente es el asesor**, no el sistema. |

## 2. Agencia y asesor

| Dato | Qué significa |
|---|---|
| `agencia_id` | Agencia donde se atiende al cliente. Es distinta del asesor. |
| `asesor_inicial_id` | Asesor que otorgó el primer crédito. |
| `asesor_actual_id` | Asesor que atiende hoy al cliente y a quien se envían las alertas. |

## 3. Sensibilidad del rubro frente al clima

> La Caja no tiene estos datos: **los construye el equipo de CAUCE** (por ejemplo, a partir de CENEPRED y del tipo de actividad). Cada rubro tiene una calificación de 1 (poco sensible) a 5 (muy sensible).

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
| `producto` | Nombre del producto de la Caja (ej. microempresa). |
| `destino_credito` | Para qué se usa el dinero: capital de trabajo, activo fijo o consumo. La Caja lo llama "destino". |
| `moneda` | Soles (PEN) o dólares (USD). |
| `monto_desembolsado` | Dinero que se le prestó al inicio. |
| `saldo_capital` | Lo que todavía debe de capital; es el monto expuesto de la Caja. |
| `monto_cuota` | Lo que debe pagar cada cuota. |
| `tipo_cuota` | Si paga **cuotas mensuales** o una **cuota única** (típico del crédito agrícola, que se paga al cosechar). |
| `tasa_interes_tea` | Tasa de interés anual del crédito. |
| `plazo_dias` | Duración programada del crédito, expresada en días. |
| `cuotas_pagadas` | Cuántas cuotas ya canceló. |
| `fecha_desembolso` | Cuándo empezó el crédito. |
| `fecha_cancelacion` | Cuándo termina el crédito (no confundir con el vencimiento, que es de cada cuota). Hay créditos que ya debieron cancelarse y siguen activos. |
| `estado_credito` | Situación actual: vigente, vencido, judicial, cancelado, castigado o vendido. |

## 5. Garantías del crédito

> Un crédito puede tener varias garantías a la vez. Por eso se registra **una fila por cada garantía** y el saldo se **reparte** entre ellas. Cada tipo tiene su propia tabla de provisión (Resolución SBS 11356-2008).

| Dato | Qué significa |
|---|---|
| `tipo_garantia` | Tipo de respaldo: preferida, de muy rápida realización, autoliquidable o sin garantía. |
| `valor_garantia` | Cuánto vale esa garantía si hay que ejecutarla. |
| `saldo_asignado` | Parte del saldo capital que cubre esta garantía. |
| `cobertura_garantia_pct` | Qué porcentaje de la deuda cubre esta garantía. |
| `provision_por_tramo` | Dinero a reservar por ese tramo, según la tabla que le corresponde. |

*Ejemplo:* con un saldo de S/ 1 millón: S/ 500 mil cubiertos por una casa (preferida), S/ 300 mil por un plazo fijo (autoliquidable) y S/ 200 mil sin garantía. Cada tramo usa su propia tabla.

## 6. Apoyos recibidos anteriormente

| Dato | Qué significa |
|---|---|
| `es_reprogramado` | Si el crédito de cuotas mensuales cambió su cronograma (por ejemplo, la fecha de pago pasó del 23 al 30). |
| `es_renovado` | Si un crédito de cuota única (agrícola) fue renovado. **No es lo mismo que reprogramado.** |
| `es_refinanciado` | Si el crédito fue refinanciado (casos más complejos). |
| `en_periodo_gracia` | Si actualmente tiene un tiempo sin pagar cuotas. |
| `num_reprogramaciones` | Cuántas veces se ha reprogramado. |
| `modalidad_apoyo` | Si el apoyo fue general (norma masiva de la SBS) o por evaluación individual. |
| `fecha_ultimo_apoyo` | Cuándo recibió el último apoyo (por confirmar si la Caja lo tiene registrado). |

## 7. Comportamiento de pago (corte mensual)

| Dato | Qué significa |
|---|---|
| `periodo_corte` | Mes de cierre al que corresponde la información (corte de octubre, noviembre, etc.). |
| `monto_cuota_exigible` | La cuota que le tocaba pagar ese mes (por confirmar si incluye capital e intereses). |
| `monto_pagado_mes` | Lo que realmente pagó. |
| `pago_parcial_flag` | Marca si pagó solo una parte de la cuota; es una señal temprana de falta de liquidez. |
| `dias_atraso` | Cuántos días de retraso tenía al cierre del mes. La mora se cuenta desde más de 30 días. |
| `calificacion_sbs` | Categoría interna: normal, CPP, deficiente, dudoso o pérdida. |
| `provision_estimada` | Dinero que la Caja debe reservar por ese crédito según su categoría. |

> El saldo al cierre del mes es el mismo `saldo_capital`, por eso no se repite.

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
| `cuota_total_sf_est` | Suma **estimada** de lo que paga cada mes en todas sus deudas. Es una estimación, porque el cliente no entrega ese dato. |
| `deuda_vencida_sf` | Monto vencido que tiene en otras entidades. |
| `incremento_deuda_sf_3m` | Cuánto aumentó su deuda en el sistema financiero en 3 meses (ej. de S/ 10 mil a S/ 50 mil). Indica que tomó nuevo crédito para sostenerse. |
| `calificacion_externa` | La peor calificación que tiene en el sistema financiero (normal, CPP, deficiente, dudoso o pérdida). |

## 9. Datos calculados (se derivan de los anteriores)

| Dato | Qué significa |
|---|---|
| `antiguedad_negocio_meses` | Meses que lleva el negocio funcionando. |
| `antiguedad_cliente_meses` | Meses desde su primer desembolso con la Caja. |
| `avance_credito_pct` | Porcentaje del crédito ya pagado. |
| `meses_desde_apoyo` | Meses desde su último apoyo; ayuda a detectar recaídas. |
| `dias_atraso_max_3m` / `dias_atraso_max_6m` | Mayor atraso que tuvo en los últimos 3 y 6 meses. |
| `ratio_pago_mes` | Qué proporción de la cuota pagó (pagado ÷ exigible). |
| `pagos_parciales_3m` | Cuántas veces pagó solo una parte en los últimos 3 meses. |
| `calificacion_sbs_num` | La calificación convertida a número (0 normal … 4 pérdida). |
| `meses_desde_eval_ingreso` | Qué tan antiguo es el dato de ingresos (suele ser alto). |
| `ratio_cuota_ingreso_sf` | Qué parte de su último ingreso conocido se va en cuotas estimadas del sistema financiero. |
| `sobreendeudado_flag` | Marca si destina más de 40% de su ingreso a cuotas o tiene deudas en 4 o más entidades. |
| `tiene_vencido_sf` | Marca si tiene deudas vencidas en otras entidades. |
| `aumento_entidades` | Diferencia entre entidades actuales y las del desembolso. |

**Solo disponibles en los datos sintéticos** (en la cartera real no se registran porque el ingreso no se actualiza):

| Dato | Qué significa |
|---|---|
| `variacion_ingreso_pct` | Cuánto subió o bajó su ingreso frente a su promedio. |
| `caida_ingreso_flag` | Marca si sus ingresos cayeron más de 20%. |
| `meses_con_caida_3m` | En cuántos de los últimos 3 meses cayeron sus ingresos. |

En la cartera real, la caída de ingresos se **infiere** con señales indirectas (pagos parciales, pagos de último día, aumento de deuda externa y exposición climática del rubro) y se actualiza con cada visita del asesor.

## 10. Lo que el modelo predice

| Dato | Qué significa |
|---|---|
| `deterioro_60d` | Indica si el crédito empeorará en los próximos 60 días. Es la señal con la que se generan las alertas (definición pendiente de revisión con el owner). |

## 11. Lo que CAUCE genera (salidas, no entran al modelo)

| Dato | Qué significa |
|---|---|
| `intervencion_id` | Código de cada acción; coincide con el ID de la plataforma de la Caja para ubicar al cliente. |
| `fecha_alerta` | Cuándo se generó la alerta. |
| `nivel_riesgo_asignado` | Color de la alerta: verde, amarillo, naranja o rojo. |
| `nivel_verificacion` | Cómo se confirmó la afectación: 1 remota, 2 con evidencia digital, 3 con visita. |
| `tipo_accion` | Qué se hizo: contacto preventivo, visita, reprogramación o refinanciación. |
| `tiene_evidencia_digital` | Si hay fotos o cuaderno de ventas. **Funcionalidad nueva propuesta:** hoy el asesor sube fotos solo en la etapa de admisión, no en el seguimiento. |
| `estado_negocio` | Evaluación del asesor: operativo, afectado parcial o paralizado. |
| `compromiso_pago_fecha` | Fecha en que el cliente se comprometió a pagar. |
| `resultado` | Cómo terminó: pendiente, efectiva, recaída o sin contacto. |

## 12. Datos que NO se usan

DNI, RUC, nombres y dirección escrita permanecen solo en el sistema de la Caja y **nunca** entran al análisis ni al modelo.

---

## Pendientes por confirmar con el owner

- Si el monto exigible incluye capital e intereses o solo intereses.
- Si la Caja registra la fecha del último apoyo.
- Si se mantiene `ratio_deuda_ingreso_sf` (el owner dijo que no le sonaba).
- La definición de `deterioro_60d` y de los datos de recaída.
- Cómo se identifican los créditos nuevos en otras entidades en la cartera real.
