# Pronóstico de días de atraso y gasto de provisiones por clima

Une el pronóstico de lluvias ([pronostico-riesgo.md](pronostico-riesgo.md)) con la cartera de
créditos: **qué distritos estarán en riesgo, qué clientes se verían afectados y cuánto tendría
que provisionar la Caja** en los próximos 1 a 6 meses.

> La cartera es **sintética** (clientes y créditos inventados). El clima sí es real: las
> emergencias de INDECI y la lluvia de SENAMHI deciden en qué meses y distritos los clientes
> pierden ingresos. Con datos reales solo cambia la fuente de la cartera.

## Cómo se usa

```powershell
pnpm model:train-forecast -- --horizons 4 5 6 --only catboost --trials 4   # clima a 4-6 meses (una vez)
pnpm portfolio:generate                                                     # cartera sintética
pnpm model:train-arrears                                                    # modelo de atraso
pnpm model:forecast-provisions -- --meses 3                                 # pronóstico
pnpm model:forecast-provisions -- --meses 6 --estado critico alto --top 20
pnpm model:report                                                           # gráficos
pnpm portfolio:load-db                                                      # prueba de carga en la base (se revierte)
pnpm portfolio:load-db --confirmar                                          # carga cartera + pronóstico en DATABASE_URL
pnpm advisors:create-users --confirmar                                      # login para cada asesor de la zona
```

Sin pnpm: `python -m uv run --package worker python -m worker.<comando>` (por ejemplo
`worker.forecast_provisions --meses 3`).

`portfolio:load-db` lleva la última cartera y el último pronóstico a las tablas de la base
(`distritos`, `catalogo_rubros`, `agencias`, `asesores`, `clientes`, `creditos`,
`historial_pagos_mensual`, `endeudamiento_externo`, `evaluaciones_riesgo`,
`clima_distrito_mensual` y la corrida del modelo tal cual: `pronostico_provision_corrida`,
`pronostico_provision_credito`, `pronostico_provision_zona` y `pronostico_provision_zona_mes`, de
la migración `20261204120000_provision_forecast`). Se puede repetir: los ids salen de los códigos de la cartera, así que
actualiza en vez de duplicar, y nunca borra. Lo que la cartera no trae se deriva y está explicado
en `core/modules/portfolio/domain/load_rules.py`: agencia por provincia, 5 rubros nuevos con su
sensibilidad, segmento y producto según el tipo de crédito, monto pagado según el cambio en días
de atraso y nivel de riesgo (crítico→rojo, alto→naranja, medio→amarillo, bajo→verde).

La API lee la cartera y el pronóstico de la base (`DATA_SOURCE=database`, por defecto; `files`
vuelve a los parquet). Los lee una vez al arrancar y los refresca en segundo plano cada
`DATA_CACHE_SECONDS` (300), así que ninguna petición espera a la base salvo justo al arrancar.

`advisors:create-users` da un usuario a cada asesor de la zona del gerente
(`PORTFOLIO_ZONE_DEPARTMENTS`), en orden de código: `asesor01@cajatrujillo.com` con contraseña
`asesor01`, `asesor02`… (datos de demo). Cada uno queda con rol `analyst` y enlazado a su fila
(`asesores.user_id`), y la API le muestra solo sus clientes. Sin `--confirmar` solo lista los
usuarios. Se puede repetir: un usuario que ya existe conserva su id y recibe la contraseña de
nuevo. Un usuario sin asesor enlazado (por ejemplo, `asesor@cajatrujillo.demo`) sigue viendo al
asesor demo (`PORTFOLIO_DEMO_ADVISOR_ID`).

## El proceso

```
[clima]   distrito + mes  ──► probabilidad de emergencia en t+1 .. t+6 ──► estado: crítico / alto / medio / bajo
                                         │ (une por distrito del negocio)
[atraso]  cliente + crédito + historial + clima pronosticado ──► P(tramo de atraso) en t+h
                                         │ (reglas fijas SBS, sin ML)
          tramo + tipo de crédito ──► categoría (Normal, CPP, Deficiente, Dudoso, Pérdida)
          categoría + saldo por garantía ──► provisión requerida
          provisión requerida − provisión constituida ──► gasto de provisiones
```

### Ventana de 1 a 6 meses

El usuario elige "los próximos N meses" (desde el mes siguiente al último dato):

- **Estado de la zona**: el peor estado de los N meses. Crítico si la probabilidad es ≥ 70 %;
  alto si supera el umbral de alerta del modelo de ese horizonte; medio si supera la tasa habitual
  (17 %); bajo en otro caso. También se guardan la probabilidad máxima, la de al menos una
  emergencia y el mes pico.
- **Gasto de provisiones**: provisión requerida **esperada al final** de la ventana menos la
  provisión constituida hoy. Las provisiones son un saldo, así que no se suman mes a mes.
  `esperada = Σ P(tramo) × provisión si terminara en ese tramo` (saldo y garantías como hoy: el
  gasto mide solo el cambio de categoría).
- **Cliente afectado**: en algún mes de la ventana es más probable que no (≥ 50 %) que esté en una
  categoría peor que la de hoy.

Se calculan las seis ventanas de una vez y se guardan; el mapa y los filtros solo leen.

### Tramos que predice el modelo

Los tramos contienen todos los cortes de la tabla de clasificación, así cada tramo cae en una sola
categoría para cualquier tipo de crédito:

| Tramo   | Micro, pequeña, consumo | Hipotecario | Corporativo, grande, mediana |
| ------- | ----------------------- | ----------- | ---------------------------- |
| 0       | Normal                  | Normal      | Normal                       |
| 1-8     | Normal                  | Normal      | CPP                          |
| 9-30    | CPP                     | Normal      | CPP                          |
| 31-60   | Deficiente              | CPP         | CPP                          |
| 61-120  | Dudoso                  | Deficiente  | Deficiente                   |
| 121-365 | Pérdida                 | Dudoso      | Dudoso                       |
| >365    | Pérdida                 | Pérdida     | Pérdida                      |

## Archivos

**Cartera** (`data/synthetic/cartera/<fecha>/`): `clientes`, `creditos`, `snapshot_mensual`
(crédito × mes: saldo, días de atraso, las 4 columnas de saldo por garantía, ingreso, deuda en el
sistema, entidades, cuota/ingreso, créditos nuevos, reprogramación, categoría y provisión) y
`asesores`. Su `README.md` describe las columnas y las reglas del generador.

**Pronóstico** (`data/predictions/provisiones/<último mes de datos>/`), una fila por ventana
(`meses` = 1..6):

| Archivo                       | Una fila por                   | Para                                                                                                              |
| ----------------------------- | ------------------------------ | ----------------------------------------------------------------------------------------------------------------- |
| `pronostico_zona.parquet`     | distrito × ventana (los 1,891) | el mapa: estado, prob. máxima, mes pico, clientes, afectados, gasto                                               |
| `pronostico_zona_mes.parquet` | distrito × mes                 | la evolución mes a mes                                                                                            |
| `pronostico_credito.parquet`  | crédito × ventana              | la lista filtrable: cliente, asesor, zona, estado, categoría hoy y esperada, P(deterioro), gasto, P de cada tramo |
| `resumen.json`                | ventana                        | totales por estado y gasto total                                                                                  |

## API (solo lectura)

El worker calcula y guarda las seis ventanas; la API solo filtra lo guardado
(`CREDIT_RISK_PREDICTIONS_DIR`, por defecto `data/predictions/provisiones`). Todas piden el token
de Supabase como el resto de `/api/v1` y responden `{ "data": ... }`.

| Endpoint                                          | Para                                                                                                                                          |
| ------------------------------------------------- | --------------------------------------------------------------------------------------------------------------------------------------------- |
| `GET /api/v1/credit-risk/forecast/options`        | valores de los filtros: estados, departamentos, agencias, asesores, rubros, tipos de crédito                                                  |
| `GET /api/v1/credit-risk/forecast/summary`        | totales de la ventana: zonas por estado, clientes, afectados, provisión constituida y esperada, gasto (total y por estado)                    |
| `GET /api/v1/credit-risk/forecast/zones`          | el mapa: los 1,891 distritos con estado, prob. máxima, mes pico, clientes, afectados y gasto                                                  |
| `GET /api/v1/credit-risk/forecast/zones/{ubigeo}` | un distrito y su probabilidad mes a mes (1 a 6)                                                                                               |
| `GET /api/v1/credit-risk/forecast/credits`        | la lista de clientes/créditos paginada (`limit`, `offset`) y ordenada (`orden=gasto`, `prob_deterioro`, `saldo`, `dias_atraso`, `prob_clima`) |
| `GET /api/v1/credit-risk/models`                  | reportes de los modelos (métricas, comparación, importancias) para los gráficos del front                                                     |

Filtros (query) de `summary`, `zones` y `credits`: `meses` (1 a 6, por defecto 3), `estado`
(se repite: `estado=critico&estado=alto`), `departamento`, `provincia`, `ubigeo`, `asesor_id`,
`agencia_id`, `rubro`, `tipo_credito`, `solo_afectados` y, en `zones`, `solo_con_clientes`. Si se
filtra por algo del crédito (asesor, agencia, rubro, tipo, afectados) las cifras de clientes y gasto
de cada distrito se recalculan solo con esos créditos; el estado climático no cambia.

## Variables del modelo de atraso

Todas se conocen al cierre del mes `t` (ver `credit_risk/domain/features.py`): tipo de crédito,
tipo de persona, fuente de ingreso, rubro, tipo de local, trabajadores, antigüedad, saldo, cuota,
avance de pago, cobertura de garantías, días de atraso actuales e historial (máximo 6 meses,
meses con atraso en 12), ingreso y su variación, cuota/ingreso, entidades, deuda total y su
crecimiento, créditos nuevos en 3 meses, sobreendeudamiento, reprogramación, emergencias
observadas en su distrito y el **clima pronosticado** para la ventana (probabilidad del mes, máxima,
de al menos una emergencia y meses en alerta).

La exposición de cada rubro al clima **no** es una variable: el generador la usa en secreto y el
modelo tiene que descubrirla a partir del rubro. El reporte del entrenamiento muestra cuánto sube
la probabilidad de deterioro de cada rubro cuando su distrito está en alerta.

## Cómo se eligió el modelo de atraso

1. **Cartera natural.** El generador simula 7 años antes de 2021 (calentamiento) para que la
   cartera llegue estable: sin eso la mora arrancaba en 11 % y bajaba sola hasta 2023. Ahora
   ronda 4 % en meses tranquilos y sube solo con las lluvias reales (abril 2023: ~9 %; abril
   2025: ~7,5 %), sobre todo en agro y pesca (ver `cartera_mora_mensual.png`).
2. **Partición en el tiempo.** Ajuste: créditos cuyo resultado se conoce antes de 2024-01.
   Validación: créditos emitidos en 2024 (elige al ganador). Prueba: emitidos desde 2025-01
   (solo se mira al final). Ningún resultado de validación o prueba se usa para ajustar.
3. **Candidatos**, con las mismas filas y variables: regresión logística multinomial,
   HistGradientBoosting, LightGBM, XGBoost y CatBoost, contra la línea base (matriz de
   transición: dónde está el crédito hoy y cómo suelen moverse, sin cliente ni clima).
4. **Métrica de elección: log loss** de los 7 tramos (la provisión esperada usa las
   probabilidades, así que deben estar bien calibradas). Se reportan también AUC de deterioro y
   provisión esperada vs real.
5. **Parada temprana en el tiempo.** Primer intento: los árboles reservaban filas al azar para
   decidir cuántos árboles usar y casi no superaban a la línea base (log loss 0,501 vs 0,510;
   provisión −16 %): las filas de un mismo crédito son casi copias, así que el modelo memorizaba
   créditos. Reservando los últimos 6 meses del ajuste para decidir cuántos árboles usar, y
   luego reentrenando con todo, los cuatro modelos de árboles bajaron a 0,468–0,470 en validación
   y la provisión esperada quedó a −2 / −3,5 % de la real.

## Resultados

Corrida final (una sola versión): cartera `data/synthetic/cartera/2026-12-04` (2 496 clientes,
2 810 créditos activos, saldo S/ 50,1 millones), clima con datos hasta 2025-12, pronóstico en
`data/predictions/provisiones/2025-12/`. Gráficos en [img/modelos/](img/modelos/)
(`pnpm model:report` los regenera).

### Comparación de modelos de atraso

Validación: 115 284 filas de créditos emitidos en 2024 (ningún modelo las vio al ajustar). Prueba:
121 086 filas emitidas desde 2025-01.

| Modelo                            | Log loss valid. | AUC deterioro | Provisión esp. vs real | Log loss prueba | Seg.  |
| --------------------------------- | --------------- | ------------- | ---------------------- | --------------- | ----- |
| Matriz de transición (línea base) | 0,5100          | 0,657         | +3,0 %                 | 0,5437          | –     |
| **CatBoost (ganador)**            | **0,4682**      | 0,869         | −1,9 %                 | 0,4946          | 84    |
| XGBoost                           | 0,4689          | 0,870         | −3,5 %                 | 0,4937          | 94    |
| LightGBM                          | 0,4691          | 0,869         | −3,0 %                 | 0,4942          | 44    |
| HistGradientBoosting              | 0,4700          | 0,869         | −3,5 %                 | 0,4962          | 50    |
| Regresión logística multinomial   | 0,4824          | 0,853         | −1,8 %                 | 0,5078          | 1 013 |

![Comparación de modelos de atraso](img/modelos/atraso_comparacion_modelos.png)

Los cuatro modelos de árboles quedan casi empatados; gana CatBoost por menor log loss en
validación (la regla fijada antes de mirar la prueba) y además es el que mejor acierta la provisión
total. Se reentrena con todo el periodo (483 679 filas, objetivo hasta 2024-12).

**Modelo final en prueba** (créditos emitidos desde 2025-01):

| Métrica                          | CatBoost | Línea base |
| -------------------------------- | -------- | ---------- |
| Log loss (menor es mejor)        | 0,4907   | 0,5437     |
| Acierto de tramo                 | 84,8 %   | 84,4 %     |
| Acierto de categoría SBS         | 93,9 %   | 93,6 %     |
| AUC de deterioro (Normal → peor) | 0,883    | 0,660      |
| Provisión esperada vs real       | +1,4 %   | +3,4 %     |

El acierto de tramo casi no cambia porque la mayoría de créditos sigue al día; la ganancia está
en **ordenar quién se deteriora** (AUC 0,88 vs 0,66) y en dar probabilidades bien calibradas, que
es lo que usa la provisión esperada. El log loss sube con el horizonte (0,437 a 1 mes, 0,533 a 6) y
el AUC se mantiene en 0,875–0,887 ([gráfico](img/modelos/atraso_metricas_por_horizonte.png)).

### Qué datos pesan más

Importancia por permutación en prueba (cuánto empeora el log loss al desordenar):

| Grupo                                                        | Aumento del log loss |
| ------------------------------------------------------------ | -------------------- |
| Atraso actual e historial                                    | +0,219               |
| Endeudamiento (cuota/ingreso, entidades, sobreendeudamiento) | +0,205               |
| Horizonte                                                    | +0,022               |
| Crédito                                                      | +0,006               |
| **Clima pronosticado**                                       | **+0,005**           |
| Ingresos                                                     | +0,003               |
| Rubro y actividad                                            | +0,002               |
| Clima observado                                              | +0,001               |
| Negocio                                                      | +0,001               |

Variables sueltas más influyentes: `ratio_cuota_ingreso`, `tramo_actual`, `dias_atraso`,
`horizonte`, `dias_atraso_max_6m`, `num_entidades`, `sobreendeudado`; la primera de clima es
`clima_prob_mes` (puesto 11).

![Importancia por grupo](img/modelos/atraso_importancia_grupos.png)

El clima pesa poco en el promedio porque en un mes cualquiera la mayoría de distritos no tiene
emergencia, pero **el modelo sí aprendió a quién golpea**: con el mismo crédito Normal, pasar de
calma a alerta climática sube la probabilidad de deterioro +11,5 puntos en hortalizas y frutas,
+9,7 en arroz y +8,1 en pesca, y solo +1,4–1,7 en empleo dependiente. Ese orden coincide con la
exposición secreta del generador (Spearman 0,85), que el modelo nunca vio.

![Efecto del clima por rubro](img/modelos/atraso_efecto_clima_por_rubro.png)

### Pronóstico (datos hasta 2025-12)

| Ventana | Hasta   | Crítico | Alto  | Medio | Bajo | Clientes afectados | Gasto de provisiones esperado |
| ------- | ------- | ------- | ----- | ----- | ---- | ------------------ | ----------------------------- |
| 1 mes   | 2026-01 | 73      | 539   | 773   | 506  | 24 (1,0 %)         | S/ 47 992                     |
| 2 meses | 2026-02 | 190     | 835   | 692   | 174  | 51 (2,0 %)         | S/ 167 085                    |
| 3 meses | 2026-03 | 318     | 1 069 | 434   | 70   | 72 (2,9 %)         | S/ 316 809                    |
| 4 meses | 2026-04 | 318     | 1 069 | 434   | 70   | 86 (3,4 %)         | S/ 469 885                    |
| 5 meses | 2026-05 | 318     | 1 069 | 434   | 70   | 100 (4,0 %)        | S/ 629 424                    |
| 6 meses | 2026-06 | 318     | 1 069 | 434   | 70   | 102 (4,1 %)        | S/ 694 168                    |

Provisión constituida hoy: S/ 2 281 267. Los estados de las zonas dejan de cambiar desde la
ventana de 3 meses porque el peor mes ya cae en la temporada de lluvias (enero a marzo); el gasto
sigue subiendo porque el deterioro se acumula. A 1 mes, las zonas en estado medio dan reversión
neta (−S/ 50 646: créditos atrasados que se espera que se recuperen).

![Mapa del estado climático](img/modelos/pronostico_mapa_estado_climatico.png)
![Gasto y afectados por ventana](img/modelos/pronostico_gasto_y_afectados.png)

Modelo de clima (detalle en [pronostico-riesgo.md](pronostico-riesgo.md)): CatBoost gana los
horizontes 1 a 3 en PR-AUC de validación (0,394 / 0,363 / 0,360, frente a 0,238 de la mejor
línea base); por eso en 4 a 6 meses solo se entrenó CatBoost (0,350 / 0,343 / 0,331)
([comparación](img/modelos/clima_comparacion_modelos.png),
[variables](img/modelos/clima_importancia_variables.png)).

### Verificación

- Revisión de punta a punta de los archivos reales (71 comprobaciones, 0 fallas):
  - 1 891 distritos y todos los créditos activos en las 6 ventanas;
  - P(tramos) suma 1;
  - provisión requerida = Σ P(tramo) × provisión SBS, recalculada por otro camino;
  - gasto = requerida − constituida;
  - categoría y constituida actuales según la tabla SBS;
  - estado = peor mes de la ventana;
  - sumas por distrito y totales por ventana;
  - la API con el contenedor real: filtros, orden, 404, 422 y 401.
- Pruebas: core 307, api 43, worker 20; ruff, mypy estricto e import-linter sin errores.

### Límites

- La cartera es inventada: las cifras en soles muestran el método, no la exposición real de la
  Caja. El clima (INDECI, SENAMHI) sí es real.
- Recall de deterioro con umbral 50 %: 7 %. El modelo da probabilidades moderadas; por eso el
  gasto usa la provisión esperada (probabilidades) y no una clasificación sí/no.
- Saldo y garantías se mantienen como hoy: el gasto mide solo el cambio de categoría.
- El pronóstico de clima a 4–6 meses usa solo CatBoost (los otros candidatos no se entrenaron en
  esos horizontes).
