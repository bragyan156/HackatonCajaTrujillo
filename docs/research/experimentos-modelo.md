# Experimentos: qué modelo predice mejor las emergencias por lluvias

Compara los modelos que ganaron en los 9 papers de referencia
([papers-ml-riesgo.md](papers-ml-riesgo.md)), cuatro modelos propuestos y tres líneas base sin ML,
sobre el dataset distrito × mes ([../raw-data/DATASET.md](../raw-data/DATASET.md)).

> Para **pronosticar meses futuros** con probabilidad calibrada, ver
> [pronostico-riesgo.md](pronostico-riesgo.md). Este documento describe el modelo que usa los
> datos del propio mes.

## Cómo correrlo

```powershell
pnpm model:experiment
pnpm model:experiment -- --trials 5 --only xgboost lightgbm persistencia
```

Sin pnpm:

```powershell
python -m uv run --package worker python -m worker.run_risk_experiments
```

| Opción | Por defecto | Qué hace |
|---|---|---|
| `--dataset` | el `dataset.parquet` más reciente de `data/processed/risk_dataset/` | dataset a usar |
| `--out` | `data/experiments` | carpeta de salida (se crea `<YYYY-MM-DD>/`) |
| `--trials` | 20 | tope de pruebas de hiperparámetros por modelo |
| `--maxent-rows` | 50000 | filas de la submuestra estratificada de Maxent |
| `--only` | todos | correr solo algunos modelos (stacking arrastra RF, XGBoost y LightGBM) |
| `--shap-rows` | 2000 | filas de test para el SHAP del ganador; 0 lo desactiva |

La corrida completa del 2026-12-03 tardó 55 minutos en un portátil de 8 núcleos.

### Salida: `data/experiments/<YYYY-MM-DD>/`

| Archivo | Contenido |
|---|---|
| `results.csv` | una fila por modelo y partición (valid, test) con todas las métricas, umbral, tiempos, hiperparámetros y notas |
| `results.md` | tablas resumen (test y valid, ordenadas por PR-AUC), ganador, SHAP y métricas por región y año |
| `best_model.joblib` | `{"model", "name", "threshold", "features"}` del ganador (pickle: cargar solo archivos propios) |
| `shap_top15.csv` | las 15 variables con mayor media de \|SHAP\| del ganador en test |
| `calibration.csv` | curva de calibración del ganador en test (10 tramos iguales de probabilidad) |
| `metrics_by_segment.csv` | métricas del ganador en test por región natural y por año |

## Código

Módulo `packages/core/src/core/modules/risk_model/`, con las capas del repo:

- `domain/metrics.py`: todas las métricas en numpy puro (sin sklearn), con las mismas definiciones
  que sklearn (las pruebas lo comparan). También el umbral que maximiza F1 y la curva de calibración.
- `domain/selection.py`: el criterio de elección del mejor modelo.
- `application/services/risk_model_service.py`: orquesta el experimento a través de puertos
  (datos, candidatos, explicador SHAP, escritor).
- `infrastructure/adapters/`: carga del parquet (polars), candidatos (sklearn, xgboost, lightgbm,
  catboost, imbalanced-learn, elapid), SHAP y escritura de archivos.
- Cableado: `build_risk_model_service` en `core/container.py`. Comando:
  `apps/worker/src/worker/run_risk_experiments.py`.

## Protocolo

1. **Datos.** `dataset.parquet` con las 52 variables numéricas de `features.json["features"]`,
   exactamente esa lista. Objetivo `emergencia_lluvias`. Partición temporal de la columna `split`:
   train 2003-2019 (385.764 filas, 5,3 % positivos), valid 2020-2022 (68.076, 7,3 %) y test
   2023-2025 (68.076, 17,0 %). Nunca se parte al azar.
2. **Entrenamiento y búsqueda.** Cada modelo de ML se entrena con train. Los hiperparámetros se
   eligen con una búsqueda aleatoria acotada (`ParameterSampler`, `random_state=42`): cada prueba
   se entrena en train y se puntúa con PR-AUC en valid; queda la mejor. Tope de pruebas por modelo:
   RF 10, XGBoost 20, LightGBM 20, CatBoost 10, Balanced RF 10, HistGradientBoosting 20, regresión
   logística 5 (los 5 valores de C de la grilla), KNN 8, Maxent 4. Stacking no busca: reutiliza los hiperparámetros
   ganadores de RF, XGBoost y LightGBM.
3. **Umbral.** Para cada modelo, el umbral de decisión es el que maximiza F1 en valid
   (`score >= umbral` es alarma). Se aplica sin cambios en test.
4. **Elección.** Mejor PR-AUC en valid. Si dos modelos quedan a 0,001 o menos, decide F1 y luego MCC.
5. **Test.** Se evalúa una sola vez, al final, después de elegir, con los umbrales ya fijos.
6. **Ganador.** SHAP (top 15), curva de calibración y métricas por región natural y por año, todo en
   test.
7. `random_state=42` en todos los modelos y muestreos. Se registra el tiempo de entrenamiento de la
   configuración elegida y el tiempo total de su búsqueda.

### Por qué PR-AUC y no accuracy

Con 5-7 % de positivos en train y valid, un modelo que siempre dice "no hay emergencia" tiene 93-95 %
de accuracy y no sirve para nada. PR-AUC (Average Precision) mide qué tan bien se ordenan los
positivos arriba, sin depender del umbral, y su valor de azar es la tasa de positivos (0,073 en
valid), así que refleja directamente la dificultad del desbalance. ROC-AUC también ignora el umbral,
pero con muchos negativos se ve optimista porque premia acertar en los negativos fáciles. F1, MCC,
kappa y CSI se reportan en el umbral elegido.

### Modelos y manejo del desbalance

| Modelo | Origen | Desbalance |
|---|---|---|
| Random Forest | papers #1, #5, #8, #9 | `class_weight` balanced o balanced_subsample (se busca) |
| XGBoost | papers #2, #6 | `scale_pos_weight` = negativos / positivos de train |
| LightGBM | paper #3 | `scale_pos_weight` = negativos / positivos de train |
| Stacking RF + XGBoost + LightGBM → regresión logística | paper #4 | el de cada base; meta-modelo con `class_weight=balanced` |
| Maxent (elapid) | paper #7 | `class_weights` de elapid (peso presencia/fondo, se busca) |
| CatBoost | propuesto | `auto_class_weights=Balanced` |
| Balanced Random Forest | propuesto | submuestreo de la clase mayoritaria en cada árbol |
| HistGradientBoosting | propuesto | `class_weight=balanced` |
| Regresión logística (variables estandarizadas) | propuesto | `class_weight=balanced` |
| KNN (variables estandarizadas) | pedido aparte (probado en el paper #9, no ganó) | ninguno: KNN no admite pesos de clase; lo compensa el umbral elegido en valid |
| Persistencia: `emerg_lag1` | línea base | no aplica |
| Climatología: `emerg_hist_tasa` | línea base | no aplica |
| Regla de lluvia: `lluvia_ratio_clim > umbral` | línea base | umbral elegido en valid |

Detalles:

- **Stacking:** `StackingClassifier` de sklearn. El meta-modelo se entrena con predicciones fuera de
  pliegue de 3 pliegues estratificados de train (los pliegues no respetan el tiempo, pero solo
  sirven para combinar las tres bases; la evaluación sí es temporal).
- **Maxent:** elapid `MaxentModel` con salida cloglog. Emergencia = presencia; sin emergencia = fondo.
  Es viable, pero lento con 385 mil filas (unos 80 s por ajuste con 50 mil filas y variables lineales
  + bisagra; las de producto tardan más del doble y rinden menos), así que **se entrena con una
  submuestra estratificada de 50.000 filas de train**. Si elapid fallara, el código lo reemplaza por
  una regresión logística L1 y lo anota.
- **KNN:** `KNeighborsClassifier` con búsqueda por fuerza bruta (con 52 variables, los árboles
  KD no ayudan), sobre las 385 mil filas de train. "Entrenar" solo guarda los datos (0,4 s); el
  costo está en predecir: unos 50 s por cada 68 mil filas.
- **Líneas base:** su puntaje es la propia columna. La regla de lluvia no da probabilidades, por eso
  su Brier y log loss quedan vacíos. La persistencia da 0/1, por eso su log loss es enorme.
- **SHAP:** TreeExplainer exacto para los modelos de boosting (sobre 2.000 filas de test). Para RF,
  Balanced RF, stacking y modelos lineales, explicador por permutación (200 filas de test, fondo de
  50, 2 permutaciones), porque TreeSHAP con bosques profundos es muy lento. El método usado queda
  en `shap_top15.csv`.

## Resultados

Corrida del 2026-12-03 sobre `data/processed/risk_dataset/2026-12-03/dataset.parquet`.
Archivos en `data/experiments/2026-12-03/` (no se versionan; se regeneran con `pnpm model:experiment`).

### Test 2023-2025 (68.076 filas, 17,0 % positivos), ordenado por PR-AUC

Umbral = el que maximiza F1 en valid. Tiempo = entrenamiento de la configuración elegida
(entre paréntesis, la búsqueda completa).

| Modelo | Origen | ROC-AUC | PR-AUC | Acc | Bal. acc | Prec | Recall | Espec | F1 | Kappa | MCC | CSI | Brier | Log loss | Umbral | Tiempo (s) |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| **CatBoost** | propuesto | 0,862 | **0,588** | 0,844 | 0,753 | 0,536 | 0,615 | 0,891 | 0,573 | 0,478 | 0,479 | 0,401 | 0,189 | 0,563 | 0,770 | 21,9 (335) |
| LightGBM | paper #3 | 0,861 | 0,584 | 0,847 | 0,745 | 0,546 | 0,590 | 0,900 | 0,567 | 0,475 | 0,475 | 0,396 | 0,174 | 0,520 | 0,785 | 10,7 (278) |
| XGBoost | papers #2, #6 | 0,860 | 0,584 | 0,839 | 0,753 | 0,523 | 0,622 | 0,884 | 0,568 | 0,470 | 0,473 | 0,397 | 0,196 | 0,579 | 0,779 | 6,8 (257) |
| Stacking RF+XGB+LGBM | paper #4 | 0,862 | 0,582 | 0,847 | 0,747 | 0,545 | 0,597 | 0,898 | 0,570 | 0,477 | 0,478 | 0,398 | 0,193 | 0,580 | 0,838 | 248,6 (250) |
| HistGradientBoosting | propuesto | 0,862 | 0,581 | 0,845 | 0,751 | 0,539 | 0,608 | 0,893 | 0,571 | 0,477 | 0,478 | 0,400 | 0,186 | 0,552 | 0,786 | 15,7 (590) |
| Random Forest | papers #1, #5, #8, #9 | 0,860 | 0,575 | 0,844 | 0,745 | 0,539 | 0,595 | 0,896 | 0,565 | 0,471 | 0,472 | 0,394 | 0,173 | 0,518 | 0,734 | 68,9 (805) |
| Balanced Random Forest | propuesto | 0,860 | 0,574 | 0,842 | 0,746 | 0,532 | 0,601 | 0,892 | 0,565 | 0,469 | 0,470 | 0,393 | 0,176 | 0,526 | 0,727 | 42,0 (297) |
| KNN (k=200) | pedido (paper #9) | 0,850 | 0,567 | 0,841 | 0,740 | 0,531 | 0,587 | 0,894 | 0,557 | 0,461 | 0,462 | 0,386 | 0,114 | 0,403 | 0,159 | 0,4 (445) |
| Regresión logística | propuesto | 0,852 | 0,556 | 0,834 | 0,744 | 0,509 | 0,608 | 0,880 | 0,554 | 0,453 | 0,456 | 0,383 | 0,212 | 0,648 | 0,795 | 5,4 (26) |
| Maxent (elapid, 50 mil filas) | paper #7 | 0,844 | 0,549 | 0,844 | 0,723 | 0,542 | 0,538 | 0,907 | 0,540 | 0,446 | 0,446 | 0,370 | 0,133 | 0,486 | 0,653 | 129,9 (478) |
| Persistencia | línea base | 0,684 | 0,315 | 0,822 | 0,684 | 0,477 | 0,473 | 0,894 | 0,475 | 0,368 | 0,368 | 0,312 | 0,178 | 6,406 | 1 | 0 |
| Climatología | línea base | 0,654 | 0,281 | 0,768 | 0,583 | 0,312 | 0,302 | 0,863 | 0,307 | 0,167 | 0,167 | 0,181 | 0,147 | 0,527 | 0,100 | 0 |
| Regla de lluvia | línea base | 0,669 | 0,243 | 0,608 | 0,632 | 0,253 | 0,669 | 0,596 | 0,367 | 0,160 | 0,200 | 0,225 | – | – | 0,921 | 0 |

### Valid 2020-2022 (68.076 filas, 7,3 % positivos): donde se elige

| Modelo | PR-AUC | ROC-AUC | F1 | MCC | Umbral |
|---|---|---|---|---|---|
| **CatBoost** | **0,423** | 0,868 | 0,444 | 0,398 | 0,770 |
| LightGBM | 0,416 | 0,866 | 0,446 | 0,400 | 0,785 |
| HistGradientBoosting | 0,415 | 0,867 | 0,443 | 0,397 | 0,786 |
| XGBoost | 0,414 | 0,865 | 0,441 | 0,396 | 0,779 |
| Stacking | 0,410 | 0,866 | 0,445 | 0,399 | 0,838 |
| Regresión logística | 0,401 | 0,857 | 0,438 | 0,391 | 0,795 |
| Random Forest | 0,397 | 0,864 | 0,432 | 0,385 | 0,734 |
| Balanced Random Forest | 0,394 | 0,864 | 0,435 | 0,388 | 0,727 |
| KNN (k=200) | 0,386 | 0,849 | 0,420 | 0,373 | 0,159 |
| Maxent | 0,385 | 0,853 | 0,421 | 0,373 | 0,653 |
| Climatología | 0,185 | 0,711 | 0,256 | 0,188 | 0,100 |
| Persistencia | 0,173 | 0,653 | 0,354 | 0,303 | 1 |
| Regla de lluvia | 0,103 | 0,658 | 0,194 | 0,131 | 0,921 |

KNN se agregó después, con el mismo protocolo, en una corrida aparte
(`pnpm model:experiment -- --only knn persistencia climatologia regla_lluvia --out data/experiments/knn --shap-rows 0`,
archivos en `data/experiments/knn/2026-12-03/`). Las líneas base de esa corrida dan exactamente los
mismos números, así que las dos corridas son comparables. La próxima corrida completa ya incluye KNN.

### Modelo elegido: CatBoost

- **Por qué:** mayor PR-AUC en valid (0,423; el segundo, LightGBM, 0,416). La diferencia (0,007)
  supera la tolerancia de empate (0,001), así que no hizo falta desempatar por F1/MCC.
- **Confirmación en test:** también queda primero en PR-AUC (0,588), con el mejor CSI (0,401) y MCC
  (0,479). Pero LightGBM, XGBoost, stacking y HistGradientBoosting quedan a menos de 0,007: los cinco
  modelos de boosting rinden prácticamente igual, y la elección entre ellos es secundaria.
- **Configuración:** `depth=6, iterations=300, learning_rate=0.05, l2_leaf_reg=1,
  auto_class_weights=Balanced`. Umbral 0,770. Entrena en 22 s.
- **SHAP (top 5, TreeExplainer sobre 2.000 filas de test):** `mes`, `emerg_prev_12m`,
  `lluvia_ratio_clim`, `emerg_hist_tasa`, `emerg_lag1`. Siguen `lluvia_anom_mm`, `lluvia_mm`, `icen`.
  Estacionalidad, historial del distrito y lluvia anómala explican casi todo.
- **¿Aporta el ML?** Sí: en test, PR-AUC 0,588 frente a 0,315 de la mejor línea base (persistencia),
  y F1 0,573 frente a 0,475.
- **KNN:** PR-AUC 0,386 en valid (9.º de 13, junto a Maxent) y 0,567 en test. Mejor k = 200, con
  peso por distancia. Es el borde de la grilla, así que un k mayor podría rendir algo más. No pone en
  duda la elección. Sus probabilidades **subestiman** el riesgo (sin pesos de clase): cuando predice
  0,25, ocurre el 46 %. Por eso su umbral es bajo (0,159).
- **Paper frente a propuesto:** el ganador es propuesto, pero los ganadores de los papers #2, #3 y #4
  (XGBoost, LightGBM, stacking) empatan en la práctica. Random Forest (#1, #5, #8, #9) queda algo
  por debajo, y Maxent (#7), entrenado con una submuestra, es el más bajo de los modelos de ML.

### Ganador por región natural y año (test)

| Segmento | Filas | Positivos | PR-AUC | ROC-AUC | Precisión | Recall | F1 | CSI |
|---|---|---|---|---|---|---|---|---|
| Costa | 13.284 | 1.332 | 0,549 | 0,880 | 0,482 | 0,586 | 0,529 | 0,360 |
| Sierra | 43.488 | 7.882 | 0,607 | 0,865 | 0,560 | 0,627 | 0,592 | 0,420 |
| Selva alta | 5.724 | 1.550 | 0,620 | 0,798 | 0,526 | 0,629 | 0,573 | 0,401 |
| Selva baja | 5.472 | 810 | 0,423 | 0,803 | 0,426 | 0,514 | 0,466 | 0,303 |
| Sin región | 108 | 0 | – | – | 0 | 0 | 0 | 0 |
| 2023 | 22.692 | 3.589 | 0,538 | 0,841 | 0,464 | 0,624 | 0,533 | 0,363 |
| 2024 | 22.692 | 3.363 | 0,531 | 0,853 | 0,514 | 0,542 | 0,528 | 0,358 |
| 2025 | 22.692 | 4.622 | 0,690 | 0,888 | 0,622 | 0,660 | 0,641 | 0,471 |

La selva baja es la región más difícil. La mejora de 2025 va de la mano con más positivos
registrados (20 %), no necesariamente con un mejor modelo.

### Calibración (test)

| Prob. predicha (tramo) | Filas | Prob. media | Tasa observada |
|---|---|---|---|
| 0,0-0,1 | 9.140 | 0,06 | 0,007 |
| 0,2-0,3 | 8.354 | 0,25 | 0,041 |
| 0,4-0,5 | 5.490 | 0,45 | 0,101 |
| 0,6-0,7 | 5.180 | 0,65 | 0,202 |
| 0,8-0,9 | 6.410 | 0,85 | 0,452 |
| 0,9-1,0 | 5.164 | 0,94 | 0,702 |

(Tabla completa en `calibration.csv`.) El orden es correcto (más probabilidad, más emergencias),
pero los valores **sobreestiman** mucho el riesgo: es el efecto esperado de
`auto_class_weights=Balanced`. Sirve para ordenar y alertar con el umbral, no como probabilidad
literal; si se necesita una probabilidad, hay que recalibrarla (Platt o isotónica) con datos que no
se usaron para elegir el umbral.

## Cómo se usa el modelo entrenado

### Entrada: una fila con 52 números

Cada consulta es **un distrito en un mes**, como una fila de una hoja de cálculo. El modelo recibe
52 números en el orden de `features.json`; no recibe texto (ubigeo, nombres y periodo solo
identifican la fila).

| Grupo | N.º | Variables |
|---|---|---|
| Calendario | 3 | `mes`, `mes_sin`, `mes_cos` |
| Lluvia (SENAMHI) | 7 | `lluvia_mm`, `lluvia_lag1_mm`, `lluvia_3m_mm`, `lluvia_clim_mm`, `lluvia_anom_mm`, `lluvia_ratio_clim`, `lluvia_anual_clim_mm` |
| El Niño (ENFEN) | 5 | `icen`, `icen_lag1`, `icen_lag2`, `icen_3m`, `nino_costero` |
| Historial del distrito (INDECI, meses anteriores) | 4 | `emerg_lag1`, `emerg_prev_12m`, `emerg_mismo_mes_hist`, `emerg_hist_tasa` |
| Exposición y vulnerabilidad (CENEPRED) | 26 | población, viviendas, pobreza, desnutrición, salud, colegios, vías, agricultura, 7 de inundación y 8 de movimientos en masa |
| Ubicación | 7 | `latitud`, `longitud`, `altitud_m`, `region_costa`, `region_sierra`, `region_selva_alta`, `region_selva_baja` |

### Salida: un puntaje y una alerta

- **Puntaje de riesgo** entre 0 y 1 (`model.predict_proba(x)[:, 1]`).
- **Alerta = sí** cuando el puntaje es **0,770 o más** (`threshold` en `best_model.joblib`).

```python
import joblib
b = joblib.load("data/experiments/2026-12-03/best_model.joblib")
x = fila[b["features"]].to_numpy().reshape(1, -1)   # las 52 variables, en ese orden
puntaje = b["model"].predict_proba(x)[0, 1]
en_riesgo = puntaje >= b["threshold"]                 # 0,7695
```

Ejemplos reales de test: Chachapoyas, feb 2025 (83 mm, 4 emergencias en el año previo) → 0,914,
alerta, y sí hubo emergencia. Balsas, jul 2025 (7 mm, estiaje) → 0,284, sin alerta, y no hubo.

### Cuándo se dice que un distrito "está en riesgo"

El umbral 0,770 es el que maximizó F1 en valid (2020-2022). En test (2023-2025) se comporta así:

| Puntaje | Casos | Tuvieron emergencia | Parte de todas las emergencias |
|---|---|---|---|
| menos de 0,40 (bajo) | 35.147 | 3,1 % | 9,3 % |
| 0,40 a 0,77 (medio) | 19.650 | 17,2 % | 29,3 % |
| 0,77 o más (**alerta**) | 13.279 | 53,6 % | 61,5 % |

Es decir, la alerta capta 6 de cada 10 emergencias, y 1 de cada 2 alertas termina en emergencia.
Si se prefiere no perder emergencias, se baja el umbral: más avisos, más falsas alarmas. El puntaje
no es una probabilidad literal (está inflado, ver Calibración).

### Verificación independiente (2026-12-03)

- `best_model.joblib` usa las mismas 52 variables, en el mismo orden que `features.json`.
- Recalculadas con sklearn sobre todo test: ROC-AUC 0,8622, PR-AUC 0,5883, F1 0,5726, MCC 0,4795,
  iguales a `results.csv`. Recargar el archivo da las mismas predicciones.
- Sin fuga del objetivo: `emerg_lag1` es la emergencia del mes anterior en el 100 % de las filas, y
  `emerg_prev_12m` es la suma de los 12 meses anteriores en el 100 %. La variable más correlacionada
  con el objetivo llega a 0,34.

## Limitaciones

- **Submuestras:** Maxent se entrenó con 50.000 filas estratificadas de train (de 385.764), así que
  su comparación con el resto no es del todo pareja. La búsqueda de hiperparámetros fue acotada
  (10-20 pruebas por modelo; 4 para Maxent; stacking sin búsqueda propia), así que los modelos
  podrían mejorar algo con más pruebas. SHAP usa 2.000 filas de test.
- **Desbalance:** los pesos de clase (balanced, `scale_pos_weight`, `auto_class_weights`) mejoran el
  recall pero inflan las probabilidades (ver la calibración): Brier y log loss de los modelos con
  pesos no son comparables con los de una probabilidad calibrada. El umbral de F1 se eligió en valid
  con 7,3 % de positivos; con otra tasa, el umbral óptimo cambia.
- **Tendencia de reporte de INDECI:** la tasa de positivos sube de 5,3 % (train) a 7,3 % (valid) y
  17 % (test), sobre todo por más reporte desde 2021, no solo por más eventos. Por eso PR-AUC sube en
  test (0,42 → 0,59): su valor de azar es la tasa de positivos, que se duplica. Las métricas de valid
  y test no son comparables entre sí; sí lo son los modelos dentro de cada partición. Y el modelo
  aprende "dónde reporta INDECI", además de "dónde llueve": `emerg_prev_12m`, `emerg_hist_tasa` y
  `emerg_lag1` están entre las 5 variables más importantes.
- **Pocos años de validación:** valid y test tienen 3 años cada uno; un año atípico (El Niño costero
  2023, por ejemplo) pesa mucho. Las diferencias de menos de 0,01 en PR-AUC entre los modelos de
  boosting no deben leerse como una ventaja real.
- **Uso en tiempo real:** `icen` (8.º en SHAP) es una media móvil centrada que se publica meses
  después. Para pronóstico operativo hay que quitarlo y usar `icen_lag1`/`icen_lag2`, como advierte
  [DATASET.md](../raw-data/DATASET.md). Lo mismo con `lluvia_mm` del mes en curso, que solo se
  conoce al cerrar el mes.
- **CENEPRED** describe el riesgo de 2026 y se usa como atributo fijo para todos los años.
- **Stacking:** sus pliegues internos son estratificados al azar dentro de train, no temporales.
