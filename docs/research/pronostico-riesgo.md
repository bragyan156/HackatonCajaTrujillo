# Pronóstico de riesgo por lluvias: distrito + mes futuro → probabilidad

El modelo de [experimentos-modelo.md](experimentos-modelo.md) usa la lluvia y el ICEN del propio
mes, que solo se conocen cuando el mes termina. Este pronóstico usa **solo lo que se sabe antes**,
así que puede avisar con 1 a 6 meses de anticipación y da una **probabilidad calibrada**.

## Cómo se usa

```powershell
pnpm model:train-forecast                                          # una vez (unos 45 min)
pnpm model:forecast -- --mes 2026-02 --distritos 010101 200101 150101
pnpm model:forecast -- --mes 2026-01 --top 20                     # los 20 con más riesgo
```

Sin pnpm: `python -m uv run --package worker python -m worker.forecast_risk --mes 2026-02 --distritos 010101`.

**El usuario ingresa:** el mes a pronosticar (`AAAA-MM`) y uno o más distritos (ubigeo).
**El sistema arma** las 49 variables con los últimos datos disponibles y **devuelve**, por distrito:

| Campo | Ejemplo | Qué es |
|---|---|---|
| Probabilidad | 69 % | probabilidad calibrada de que INDECI registre una emergencia por lluvias ese mes |
| Nivel | alto / medio / bajo | **alto** = alerta (probabilidad ≥ umbral); **medio** = más que un distrito-mes típico (17 %); **bajo** = menos |
| Anticipación | 1 mes | meses entre el último dato y el mes pronosticado |

```text
Pronóstico para 2026-01 con datos hasta 2025-12 (1 mes(es) de anticipación).
Alerta si la probabilidad es >= 40%; un distrito-mes típico tiene 17%.

Ubigeo  Departamento   Distrito                    Prob.  Nivel
010101  AMAZONAS       CHACHAPOYAS                   69%  ALTO (alerta)
150101  LIMA           LIMA                          39%  medio
200101  PIURA          PIURA                         28%  medio
```

**Límite de fechas:** el mes debe estar a 1 a 6 meses del último dato. Hoy el dataset llega a
**2025-12**, así que se puede pronosticar de **2026-01 a 2026-06**. Para pronosticar meses
posteriores hay que actualizar los datos (`pnpm raw:ingest` y `pnpm dataset:build`) con lluvia,
ICEN y emergencias más recientes; el modelo no necesita reentrenarse para eso.

## Qué datos usa (49 variables)

Para el mes `t` pronosticado con `h` meses de anticipación (se emite al cerrar el mes `t - h`):

| Grupo | Variables | Desde cuándo se conoce |
|---|---|---|
| Calendario del mes pronosticado | `mes`, `mes_sin`, `mes_cos` | siempre |
| Normal de lluvia | `lluvia_clim_mm` (normal 1991-2020 del mes pronosticado), `lluvia_anual_clim_mm` | siempre |
| Última lluvia observada | `ult_lluvia_mm`, `ult_lluvia_3m_mm`, `ult_lluvia_anom_mm`, `ult_lluvia_ratio_clim` | mes `t - h` |
| Último El Niño publicado | `ult_icen`, `ult_icen_previo`, `ult_nino_costero` | meses `t - h - 2` y `t - h - 3` (el ICEN es una media móvil centrada que se publica después) |
| Historial de emergencias | `ult_emergencia`, `emerg_prev_12m_conocido`, `emerg_hist_tasa_conocida`, `emerg_mismo_mes_hist` | hasta `t - h` (el mismo mes de años anteriores) |
| Distrito (fijo) | 33 de CENEPRED y ubicación: población, pobreza, susceptibilidad, altitud, región… | siempre |

La prueba `test_changing_recent_months_does_not_change_the_forecast_features` cambia la lluvia y
las emergencias de los meses que todavía no se conocerían y comprueba que las variables no cambian.

## Cómo se entrena y calibra

1. **Comparación de modelos**, por horizonte, con el mismo protocolo del experimento principal:
   entrenar en 2003-2019, ajustar hiperparámetros y umbral en 2020-2022, evaluar una vez en
   2023-2025. Candidatos: los cinco mejores del experimento (CatBoost, LightGBM, XGBoost,
   HistGradientBoosting, regresión logística; hasta 8 pruebas cada uno) y tres líneas base
   (persistencia, climatología del distrito, mismo mes de años anteriores).
2. **Calibración de la probabilidad (Platt).** Los modelos con pesos de clase dan puntajes inflados.
   Se ajusta una curva logística de dos parámetros que convierte el puntaje en probabilidad sin
   cambiar el orden. Se calibra con **2023-2025**, porque refleja el nivel de reporte actual de
   INDECI (17 % de distrito-meses con emergencia frente al 5 % de 2003-2019).
3. **Chequeo honesto de la calibración:** antes, se calibra solo con 2023-2024 y se evalúa en 2025,
   un año que la calibración no vio.
4. Se guarda `data/models/risk_forecast/h<N>.joblib` (modelo + calibración + umbral) y `h<N>.json`
   (métricas). Los experimentos quedan en `data/experiments/pronostico/h<N>/<fecha>/`.

## Resultados

Entrenamiento del 2026-12-03, con datos hasta 2025-12. En los tres horizontes gana **CatBoost**.

### Qué tan bien ordena el riesgo (test 2023-2025, 17 % positivos)

| Anticipación | Modelo | ROC-AUC | PR-AUC | Precisión | Recall | Especif. | F1 | MCC | CSI |
|---|---|---|---|---|---|---|---|---|---|
| 0 meses (referencia: usa la lluvia del propio mes) | CatBoost | 0,862 | 0,588 | 0,536 | 0,615 | 0,891 | 0,573 | 0,479 | 0,401 |
| **1 mes** | CatBoost | 0,855 | 0,571 | 0,578 | 0,496 | 0,926 | 0,534 | 0,449 | 0,365 |
| **2 meses** | CatBoost | 0,842 | 0,534 | 0,561 | 0,447 | 0,929 | 0,497 | 0,412 | 0,331 |
| **3 meses** | CatBoost | 0,833 | 0,513 | 0,550 | 0,407 | 0,932 | 0,468 | 0,384 | 0,305 |

Pronosticar con un mes de anticipación cuesta poco (PR-AUC 0,588 → 0,571); con tres meses, algo más.
Aquí las métricas de umbral usan el umbral elegido en valid con el puntaje sin calibrar.

PR-AUC en test de todos los candidatos:

| Modelo | 1 mes | 2 meses | 3 meses |
|---|---|---|---|
| CatBoost | **0,570** | **0,534** | **0,512** |
| XGBoost | 0,559 | 0,519 | 0,496 |
| LightGBM | 0,559 | 0,514 | 0,490 |
| HistGradientBoosting | 0,559 | 0,511 | 0,497 |
| Regresión logística | 0,546 | 0,514 | 0,501 |
| Mismo mes de años anteriores (línea base) | 0,419 | 0,419 | 0,419 |
| Persistencia (línea base) | 0,315 | 0,222 | 0,184 |
| Climatología del distrito (línea base) | 0,280 | 0,275 | 0,273 |

**4 a 6 meses.** Como CatBoost ganó en los tres primeros horizontes, para 4, 5 y 6 meses se
entrenó solo CatBoost (4 pruebas de hiperparámetros) junto a las líneas base
(`pnpm model:train-forecast -- --horizons 4 5 6 --only catboost --trials 4`):

| Anticipación | ROC-AUC test | PR-AUC test | Brier 2025 | Recall 2025 | Precisión 2025 | Alerta si prob. ≥ |
|---|---|---|---|---|---|---|
| 4 meses | 0,825 | 0,503 | 0,116 | 0,453 | 0,631 | 42,1 % |
| 5 meses | 0,826 | 0,503 | 0,117 | 0,385 | 0,663 | 47,0 % |
| 6 meses | 0,809 | 0,484 | 0,116 | 0,408 | 0,662 | 48,4 % |

Más allá de 3 meses el modelo se apoya sobre todo en la temporada, la historia del distrito y El
Niño: la calidad baja poco porque las lluvias fuertes se concentran en meses conocidos, pero la
señal de los últimos datos observados pesa cada vez menos.

### Qué tan confiable es la probabilidad (chequeo en 2025, calibrada solo con 2023-2024)

| Anticipación | Brier | Log loss | PR-AUC | Precisión | Recall | F1 | MCC | CSI | Alerta desde |
|---|---|---|---|---|---|---|---|---|---|
| 1 mes | 0,108 | 0,341 | 0,657 | 0,630 | 0,571 | 0,599 | 0,504 | 0,428 | 40,3 % |
| 2 meses | 0,112 | 0,353 | 0,629 | 0,618 | 0,541 | 0,577 | 0,480 | 0,406 | 40,5 % |
| 3 meses | 0,115 | 0,361 | 0,615 | 0,616 | 0,484 | 0,542 | 0,447 | 0,372 | 40,5 % |

(Como referencia, el modelo sin calibrar tenía Brier 0,189.) Curva de calibración a 1 mes en 2025:

| Probabilidad dicha | 4 % | 15 % | 25 % | 35 % | 45 % | 55 % | 65 % | 75 % | 83 % |
|---|---|---|---|---|---|---|---|---|---|
| **Ocurrió** | 2 % | 13 % | 24 % | 40 % | 51 % | 63 % | 78 % | 85 % | 93 % |

Hasta ~30 % la probabilidad es casi exacta. Arriba de eso, en 2025 ocurrió algo **más** de lo
dicho, porque 2025 tuvo más reporte (20 %) que el promedio de calibración (17 %).

### Ejemplo: tres distritos, datos hasta 2025-12

| Distrito | Ene 2026 (1 mes) | Feb 2026 (2 meses) | Mar 2026 (3 meses) |
|---|---|---|---|
| Chachapoyas (010101) | 69 % alto | 78 % alto | 86 % alto |
| Lima (150101) | 39 % medio | 46 % alto | 47 % alto |
| Piura (200101) | 28 % medio | 44 % alto | 59 % alto |

Pedir 2026-04 da un error claro: está a 4 meses del último dato y hay que actualizar los datos.

Variables más importantes (SHAP, 1 mes): `mes`, `emerg_prev_12m_conocido`, `lluvia_clim_mm`,
`emerg_hist_tasa_conocida`, `ult_emergencia`, `emerg_mismo_mes_hist`, `ult_icen_previo`.

## Limitaciones

- **La probabilidad depende del nivel de reporte de INDECI.** Se calibró con 2023-2025. Si el
  reporte sigue subiendo (2025 tuvo 20 % frente al 17 % del promedio), el modelo
  **subestima un poco** las probabilidades altas, como se ve en el chequeo de 2025. Conviene
  recalibrar cada año con los datos nuevos.
- **No usa pronósticos de lluvia.** Solo sabe la lluvia observada hasta el mes anterior, la normal
  del mes y El Niño. Un pronóstico estacional de SENAMHI o un pronóstico del ICEN de ENFEN lo
  mejorarían; el proyecto todavía no descarga esas fuentes.
- **La lluvia PISCOp y el ICEN se publican con algunos días o semanas de retraso.** Las variables
  suponen que al cerrar el mes `t - h` ya están la lluvia de ese mes y el ICEN de dos meses antes.
- **"Emergencia" significa que INDECI la registró**, no que necesariamente ocurrió un desastre.
- Igual que en el experimento principal: CENEPRED es fijo (2026), los pliegues y los años de
  validación son pocos, y las diferencias de menos de 0,01 en PR-AUC no son significativas.
