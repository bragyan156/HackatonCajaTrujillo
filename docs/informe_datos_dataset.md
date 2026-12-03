## Informe breve de los datos crudos

Tienes 10 archivos (unos 174 MB) en `data/raw/`. Todos se unen por el **código de distrito (ubigeo, 6 dígitos)**.

### 1. INDECI: emergencias, lo que el modelo va a predecir

- **142.139 emergencias** entre 2003 y 2025, en **1.888 distritos**. Cada fila es una emergencia, con fecha, distrito, tipo de peligro y daños.
- Tiene 49 columnas. Las útiles son el código de distrito, el año, el mes (escrito en texto: "FEBRERO"), el tipo de peligro, la región natural, y los fallecidos, damnificados, afectados y viviendas destruidas.
- **Peligros más frecuentes:**

| **Peligro**        | **Emergencias** |
| ------------------ | --------------- |
| Lluvia intensa     | 42.824          |
| Incendio urbano    | 30.282          |
| Vientos fuertes    | 18.784          |
| Bajas temperaturas | 17.949          |
| Inundación         | 7.614           |
| Deslizamiento      | 5.911           |
| Huaico             | 2.753           |

- **Departamentos con más emergencias:** Apurímac, Huancavelica, Cusco y Ayacucho, todos de la sierra.
- **Daño acumulado:** 3.595 fallecidos, 2,46 millones de damnificados y 466 mil viviendas destruidas.
- **Cuántos casos positivos hay:** de unas 521 mil combinaciones posibles de distrito y mes, **82.710 (16 %) tuvieron al menos una emergencia**.
- **2026, primer semestre:** 9.352 emergencias de enero a junio. Aquí la columna del distrito se llama `COD_UBIGEO`; en el histórico se llama `COD. DISTRITO`.
- ⚠️ Los registros crecen mucho al final (16.401 en 2025, frente a unos 4.500 por año antes). En parte es porque ahora se reporta más, no solo porque haya más eventos.
- ⚠️ Hay emergencias no naturales, como los incendios urbanos. Para un modelo de riesgo climático conviene filtrar solo los peligros naturales.

### 2. ENFEN: índice de El Niño (ICEN)

- Un valor por mes, de **1950 a septiembre de 2026** (921 meses). Un valor de 0,4 o más indica condiciones cálidas, propias de El Niño.
- Se ven los Niños costeros de 2017 (1,31 en marzo) y 2023 (2,92 en julio).
- **2026 marca el máximo histórico: 4,50 en septiembre.** Hay un Niño fuerte en curso, así que el modelo tiene una aplicación inmediata.

### 3. SENAMHI: lluvia (PISCOp)

- Lluvia mensual en milímetros en una grilla de 210 × 174 puntos, de unos 10 km cada uno, que cubre todo el Perú.
- Son **540 meses, de 1981 a 2025**. No incluye 2026.
- Para cada distrito se promedia la lluvia de los puntos de la grilla que caen dentro de él (eso se hace con los límites de HDX).

### 4. CENEPRED: riesgo y exposición actuales (un dato fijo por distrito)

| **Tabla**                                                   | **Contenido**                                                               |
| ----------------------------------------------------------- | --------------------------------------------------------------------------- |
| Riesgo por inundación ante El Niño                          | 1.894 distritos: susceptibilidad, vulnerabilidad, valor y nivel de riesgo   |
| Riesgo por movimientos en masa                              | Lo mismo para huaicos y deslizamientos                                      |
| Centros poblados (\~95 mil)                                 | Población, viviendas y nivel de exposición                                  |
| Escuelas (\~116 mil) y establecimientos de salud (\~20 mil) | Nivel de exposición, con coordenadas                                        |
| Puntos críticos de ríos (ANA) y zonas críticas (INGEMMET)   | Con ubicación y nivel de peligro                                            |
| Déficit hídrico 2026–27                                     | 1.892 distritos, con pobreza, desnutrición, población y superficie agrícola |

Es la fuente más rica para caracterizar cada distrito. La de déficit hídrico incluso trae datos socioeconómicos.

### 5. HDX: límites distritales

- Mapas (shapefile) de país, departamento, provincia y distrito, más una tabla con códigos y nombres.
- El código viene como `PE030101`: es el ubigeo con el prefijo "PE".
- ⚠️ Hay **1.873 distritos**, frente a 1.888 en INDECI y 1.894 en CENEPRED. Los límites son de una versión anterior, así que unos 15 a 20 distritos nuevos no tendrán mapa. Hay que asignarlos al distrito del que se separaron.

### Cómo encaja todo

| **Pieza**                                                    | **Fuente**              | **Años**  |
| ------------------------------------------------------------ | ----------------------- | --------- |
| Qué predecir: hubo emergencia natural en el distrito ese mes | INDECI                  | 2003–2025 |
| Lluvia del distrito en el mes                                | PISCOp, cruzado con HDX | 1981–2025 |
| Estado de El Niño                                            | ICEN                    | 1950–2026 |
| Riesgo y exposición del distrito                             | CENEPRED                | dato fijo |

**Ventana común para entrenar: 2003–2025**, unas 520 mil filas de distrito × mes.

Hay cuatro cosas que resolver en la limpieza:

- Pasar los meses escritos en texto a número.
- Unificar el nombre de la columna del distrito entre los dos archivos de INDECI.
- Filtrar solo los peligros naturales.
- Reconciliar los distritos que no tienen mapa en HDX.



## Dataset de entrenamiento



| **#** | **Columna**            | **Qué significa**                                        | **Rol**          | **Fuente**                                                               |
| ----- | ---------------------- | -------------------------------------------------------- | ---------------- | ------------------------------------------------------------------------ |
| 1     | ubigeo                 | Código del distrito (6 dígitos)                          | ID               | CENEPRED (lista oficial de distritos)                                    |
| 2     | departamento           | Nombre del departamento                                  | ID               | CENEPRED                                                                 |
| 3     | provincia              | Nombre de la provincia                                   | ID               | CENEPRED                                                                 |
| 4     | distrito               | Nombre del distrito                                      | ID               | CENEPRED                                                                 |
| 5     | periodo                | Año y mes, por ejemplo 2017-03                           | ID               | Calculado                                                                |
| 6     | split                  | Si la fila es para entrenar, validar o probar            | ID               | Calculado (según el año)                                                 |
| 7     | **emergencia_lluvias** | **1 = hubo emergencia por lluvias ese mes; 0 = no hubo** | **Objetivo (Y)** | **INDECI** (emergencias 2003–2025)                                       |
| 8     | mes                    | Mes del año (1 a 12)                                     | Entrada          | Calculado                                                                |
| 9     | mes_sin                | El mes como ciclo (parte 1)                              | Entrada          | Calculado                                                                |
| 10    | mes_cos                | El mes como ciclo (parte 2)                              | Entrada          | Calculado                                                                |
| 11    | lluvia_mm              | Lluvia de ese mes (mm)                                   | Entrada          | SENAMHI (PISCOp) + HDX (mapa del distrito)                               |
| 12    | lluvia_lag1_mm         | Lluvia del mes anterior                                  | Entrada          | SENAMHI + HDX                                                            |
| 13    | lluvia_3m_mm           | Lluvia acumulada en los últimos 3 meses                  | Entrada          | SENAMHI + HDX                                                            |
| 14    | lluvia_clim_mm         | Lluvia normal para ese mes                               | Entrada          | SENAMHI + HDX (promedio 1991–2020)                                       |
| 15    | lluvia_anom_mm         | Cuánto llovió de más o de menos respecto a lo normal     | Entrada          | SENAMHI + HDX                                                            |
| 16    | lluvia_ratio_clim      | Cuántas veces la lluvia normal                           | Entrada          | SENAMHI + HDX                                                            |
| 17    | lluvia_anual_clim_mm   | Lluvia normal en un año completo                         | Entrada          | SENAMHI + HDX                                                            |
| 18    | icen                   | Índice de El Niño ese mes                                | Entrada          | ENFEN (ICEN)                                                             |
| 19    | icen_lag1              | Índice de El Niño el mes anterior                        | Entrada          | ENFEN                                                                    |
| 20    | icen_lag2              | Índice de El Niño hace 2 meses                           | Entrada          | ENFEN                                                                    |
| 21    | icen_3m                | Promedio del índice en los últimos 3 meses               | Entrada          | ENFEN                                                                    |
| 22    | nino_costero           | 1 si hay El Niño activo                                  | Entrada          | ENFEN                                                                    |
| 23    | emerg_lag1             | 1 si hubo emergencia el mes anterior                     | Entrada          | Calculado (INDECI)                                                       |
| 24    | emerg_prev_12m         | Meses con emergencia en el último año                    | Entrada          | Calculado (INDECI)                                                       |
| 25    | emerg_mismo_mes_hist   | Años anteriores con emergencia en este mismo mes         | Entrada          | Calculado (INDECI)                                                       |
| 26    | emerg_hist_tasa        | Fracción de meses pasados con emergencia                 | Entrada          | Calculado (INDECI)                                                       |
| 27    | inund_susc_valor       | Qué tan propenso es a inundarse (puntaje)                | Entrada          | CENEPRED (riesgo por inundación)                                         |
| 28    | inund_susc_nivel       | Qué tan propenso es a inundarse (1 a 5)                  | Entrada          | CENEPRED (riesgo por inundación)                                         |
| 29    | inund_puntos_criticos  | Puntos críticos de ríos                                  | Entrada          | CENEPRED (riesgo por inundación)                                         |
| 30    | inund_zonas_criticas   | Zonas críticas por inundación                            | Entrada          | CENEPRED (riesgo por inundación)                                         |
| 31    | inund_vuln_nivel       | Vulnerabilidad ante inundación (1 a 5)                   | Entrada          | CENEPRED (riesgo por inundación)                                         |
| 32    | inund_riesgo_valor     | Riesgo de inundación (puntaje)                           | Entrada          | CENEPRED (riesgo por inundación)                                         |
| 33    | inund_riesgo_nivel     | Riesgo de inundación (1 a 5)                             | Entrada          | CENEPRED (riesgo por inundación)                                         |
| 34    | mm_susc_valor          | Qué tan propenso es a huaicos o deslizamientos (puntaje) | Entrada          | CENEPRED (riesgo por movimientos en masa)                                |
| 35    | mm_susc_nivel          | Qué tan propenso es a huaicos o deslizamientos (1 a 5)   | Entrada          | CENEPRED (riesgo por movimientos en masa)                                |
| 36    | mm_zonas_criticas      | Zonas críticas por huaicos o deslizamientos              | Entrada          | CENEPRED (riesgo por movimientos en masa)                                |
| 37    | mm_inventario_peligros | Huaicos y deslizamientos ya registrados                  | Entrada          | CENEPRED (riesgo por movimientos en masa)                                |
| 38    | mm_vuln_valor          | Vulnerabilidad ante huaicos (puntaje)                    | Entrada          | CENEPRED (riesgo por movimientos en masa)                                |
| 39    | mm_vuln_nivel          | Vulnerabilidad ante huaicos (1 a 5)                      | Entrada          | CENEPRED (riesgo por movimientos en masa)                                |
| 40    | mm_riesgo_valor        | Riesgo de huaicos (puntaje)                              | Entrada          | CENEPRED (riesgo por movimientos en masa)                                |
| 41    | mm_riesgo_nivel        | Riesgo de huaicos (1 a 5)                                | Entrada          | CENEPRED (riesgo por movimientos en masa)                                |
| 42    | poblacion              | Habitantes                                               | Entrada          | CENEPRED (elementos expuestos)                                           |
| 43    | viviendas              | Número de viviendas                                      | Entrada          | CENEPRED (elementos expuestos)                                           |
| 44    | area_km2               | Área del distrito                                        | Entrada          | CENEPRED                                                                 |
| 45    | densidad_pob           | Habitantes por km²                                       | Entrada          | Calculado (población ÷ área, CENEPRED)                                   |
| 46    | eess_total             | Establecimientos de salud                                | Entrada          | CENEPRED (elementos expuestos)                                           |
| 47    | iiee_total             | Colegios                                                 | Entrada          | CENEPRED (elementos expuestos)                                           |
| 48    | vias_km                | Vías                                                     | Entrada          | CENEPRED (elementos expuestos)                                           |
| 49    | sup_agricola_ha        | Superficie agrícola (ha)                                 | Entrada          | CENEPRED (elementos expuestos)                                           |
| 50    | pobreza_monetaria      | Pobreza por ingresos (%)                                 | Entrada          | CENEPRED (riesgo por inundación)                                         |
| 51    | pobreza_nbi            | Pobreza por necesidades básicas (%)                      | Entrada          | CENEPRED (déficit hídrico)                                               |
| 52    | desnutricion_cronica   | Desnutrición infantil (%)                                | Entrada          | CENEPRED (déficit hídrico)                                               |
| 53    | latitud                | Ubicación norte-sur                                      | Entrada          | HDX (IGN). Los 19 distritos nuevos: CENEPRED (ubicación de sus colegios) |
| 54    | longitud               | Ubicación este-oeste                                     | Entrada          | Igual que `latitud`                                                      |
| 55    | altitud_m              | Altura sobre el mar (m)                                  | Entrada          | CENEPRED (altitud de sus colegios)                                       |
| 56    | region_costa           | 1 si es de la costa                                      | Entrada          | INDECI (región registrada)                                               |
| 57    | region_sierra          | 1 si es de la sierra                                     | Entrada          | INDECI                                                                   |
| 58    | region_selva_alta      | 1 si es de la selva alta                                 | Entrada          | INDECI                                                                   |
| 59    | region_selva_baja      | 1 si es de la selva baja                                 | Entrada          | INDECI                                                                   |

### Las fuentes

| **Fuente**    | **Qué aporta**                                                                  | **Archivo crudo en `data/raw/`**          |
| ------------- | ------------------------------------------------------------------------------- | ----------------------------------------- |
| **INDECI**    | Las emergencias: la respuesta, el historial y la región                         | indeci/…/BD_2003-2025_EMERGENCIAS.csv     |
| **SENAMHI**   | La lluvia mensual                                                               | senamhi/…/PISCOp_m.nc                     |
| **ENFEN**     | El índice de El Niño                                                            | enfen/…/ICEN.txt                          |
| **CENEPRED**  | Riesgo, exposición, población, pobreza y altitud                                | `cenepred/…/13_excel.zip` y `9_excel.zip` |
| **HDX (IGN)** | Los mapas de los distritos, para calcular la lluvia de cada uno, y su ubicación | hdx/…/per_admin_boundaries.shp.zip        |