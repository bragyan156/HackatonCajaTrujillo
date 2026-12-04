# Estado del arte: machine learning para riesgo por lluvias, inundaciones y deslizamientos

Revisión de 9 trabajos (2023–2026) relacionados con el modelo de riesgo distrito × mes del proyecto
(ver [`raw-data/DATASET.md`](../raw-data/DATASET.md)). Recopilado el 2026-12-03.

**Verificación:** todos los DOI se comprobaron en [Crossref](https://api.crossref.org) o en el propio
documento. Los valores marcados con *(resumen)* salen del resumen oficial porque el texto completo
(MDPI, Nature) no se pudo leer de forma automática; conviene confirmarlos en el PDF antes de citarlos.

## Resumen

| # | Paper | Año | DOI | Modelos | Mejor modelo | Métricas (valores) |
|---|---|---|---|---|---|---|
| 1 | **Mapeo dinámico de susceptibilidad a inundaciones por El Niño en Trujillo, Perú.** Cotrina-Teatino et al. (Univ. Nacional de Trujillo). Research Square, **preprint** | 2026 | [10.21203/rs.3.rs-11156341/v1](https://doi.org/10.21203/rs.3.rs-11156341/v1) | Random Forest, XGBoost, SVM, ANN-MLP | Random Forest | ROC-AUC 0,9166 (XGBoost 0,9099; ANN-MLP 0,8611; SVM 0,8065); AP (PR-AUC) 0,9116; accuracy 0,8371; precisión 0,8284; sensibilidad 0,8504; especificidad 0,8239; F1 0,8393 |
| 2 | **Uso de machine learning para predecir llamadas al 112 por inundaciones.** Morales et al. (Cataluña). *Nat. Hazards Earth Syst. Sci.* 26, 3943–3967 | 2026 | [10.5194/nhess-26-3943-2026](https://doi.org/10.5194/nhess-26-3943-2026) | XGBoost (principal); Random Forest, AdaBoost y regresión logística probados; comparado con los avisos oficiales | XGBoost | CSI (índice de éxito crítico) 28,77 % en municipios densos, 9,52 % en medios y 0,83 % en rurales; precisión y recall (por ejemplo, 15,47 % / 23,33 % en medios). Supera los avisos oficiales en 2 de 3 grupos |
| 3 | **Precipitación temporal compuesta para mejorar la susceptibilidad a deslizamientos.** Wang et al. (China). *npj Natural Hazards* | 2026 | [10.1038/s44304-026-00181-z](https://doi.org/10.1038/s44304-026-00181-z) | LightGBM, RF, SVM, XGBoost (según el buscador, no verificado en la página) | LightGBM | AUC: sube entre 1,0 % y 6,9 % al sumar la lluvia acumulada y la lluvia reciente *(resumen)* |
| 4 | **Ensamble *stacking* interpretable para umbrales lluvia-terreno de deslizamientos.** Zhang et al. (China). *Remote Sensing* 18(19), 3397 | 2026 | [10.3390/rs18193397](https://doi.org/10.3390/rs18193397) | RF, XGBoost, LightGBM, combinados con un modelo final (Ridge) | Stacking | AUC 0,8935 (frente a LightGBM 0,8688 y XGBoost 0,8605); F1 0,800; 90,9 % de los deslizamientos caen en zonas alta o muy alta *(resumen)* |
| 5 | **Susceptibilidad a inundaciones por El Niño 2017, cuenca del río Piura, Perú.** Badillo-Rivera et al. *Frontiers in Environmental Science* 13 | 2025 | [10.3389/fenvs.2025.1672107](https://doi.org/10.3389/fenvs.2025.1672107) | SVM y RF, cada uno con Cuantiles, Frecuencia Relativa y Pesos de Evidencia (6 modelos) | RF-WoE | AUC: entrenamiento 0,998, prueba 0,907, validación cruzada 0,936; F1 0,979 / 0,851; accuracy 0,978 / 0,848 |
| 6 | **Machine learning explicable para umbrales de lluvia que disparan deslizamientos en Italia.** Shao et al. *Applied Sciences* 15(14), 7937 | 2025 | [10.3390/app15147937](https://doi.org/10.3390/app15147937) | Modelo estadístico empírico frente a ML: XGBoost, RF, LightGBM y regresión logística | XGBoost | AUC 0,917 ± 0,026; sensibilidad 0,792 ± 0,075; especificidad 0,812 ± 0,033 *(resumen)* |
| 7 | **Áreas en riesgo de huaicos en el departamento de Lima, Perú.** Santos et al. *Climate* 13(1), 11 | 2025 | [10.3390/cli13010011](https://doi.org/10.3390/cli13010011) | Maxent (máxima entropía) | Maxent | Kappa ("extremadamente alto", sin valor en el resumen); cerca del 42 % de Lima es propenso a huaicos *(resumen)* |
| 8 | **Susceptibilidad y peligro por movimientos en masa con ML, Lima Norte, Perú.** Badillo-Rivera et al. *Geosciences* 14(6), 168 | 2024 | [10.3390/geosciences14060168](https://doi.org/10.3390/geosciences14060168) | Pesos de Evidencia, regresión logística, MLP, SVM, RF, Naive Bayes | Random Forest | AUC > 0,9 en todos los modelos. Con El Niño, el 40 % del área queda en peligro máximo *(resumen)* |
| 9 | **Modelo de ML para predecir deslizamientos por El Niño en colegios del Perú** (55.335 registros del CENEPRED). IEEE ICALTER 2023 | 2023 | [10.1109/ICALTER61411.2023.10372922](https://doi.org/10.1109/ICALTER61411.2023.10372922) | Random Forest, árbol de decisión, KNN, MLP | Random Forest | Accuracy: RF 86,23 %, árbol de decisión 83,19 %, KNN 69,85 %, MLP 41,49 % (según la página de IEEE) |

## Qué aporta a nuestro modelo

- **El modelo:** Random Forest y XGBoost/LightGBM ganan en casi todos los trabajos (#1, #2, #4, #5,
  #6, #8, #9). Son buenos candidatos para empezar.
- **Los papers más cercanos a nuestro caso:**
  - **El #2** predice **cuándo** habrá emergencias en cada municipio a partir de registros reales,
    igual que nuestro dataset con INDECI. Usa una evaluación que avanza en el tiempo, maneja el
    desbalance (pocos positivos) y mide con precisión, recall y CSI, no solo con AUC.
  - **El #3** confirma que combinar lluvia acumulada y lluvia reciente mejora la predicción. El
    dataset ya lo hace con `lluvia_3m_mm` y `lluvia_mm`.
- **Las métricas:** con solo 7 % de positivos, reportar **ROC-AUC y PR-AUC (AP)**, como el #1, más
  **precisión, recall y F1**. El accuracy solo engaña: un modelo que siempre dice "no" acertaría el
  93 %. Validar con la partición temporal (`split`), no al azar.
- **Explicabilidad:** varios trabajos (#1, #2, #4, #5, #6) usan **SHAP** para mostrar qué variables
  pesan más. Es útil para justificar el modelo ante usuarios no técnicos.
- **La diferencia del proyecto:** casi todos estos trabajos (#1, #3 a #9) son **mapas estáticos** de
  zonas propensas. Nuestro modelo predice **riesgo mes a mes** por distrito con lluvia (SENAMHI),
  El Niño (ENFEN), historial (INDECI) y exposición (CENEPRED), y eso es lo que lo distingue.

## Advertencias para citar

- El #1 es un **preprint**, todavía no revisado por pares. Hay que citarlo como tal.
- Los valores marcados *(resumen)* (#3, #4, #6, #7, #8) deben confirmarse en el texto completo,
  abriendo el DOI en el navegador.
- En el #5, el resumen da AUC de entrenamiento 0,988, pero la tabla 5 del artículo da 0,998.

## Fuentes

- [Trujillo, Research Square (PDF)](https://assets-eu.researchsquare.com/files/rs-11156341/v1_covered_1d360068-9797-4f27-b432-d0d0e59be711.pdf?c=1791788935)
- [NHESS, llamadas 112](https://nhess.copernicus.org/articles/26/3943/2026/)
- [npj Natural Hazards](https://www.nature.com/articles/s44304-026-00181-z)
- [Remote Sensing, stacking](https://www.mdpi.com/2072-4292/18/19/3397)
- [Frontiers, Piura](https://www.frontiersin.org/journals/environmental-science/articles/10.3389/fenvs.2025.1672107/full)
- [Applied Sciences, Italia](https://doi.org/10.3390/app15147937)
- [Climate, huaicos de Lima](https://mdpi.com/2225-1154/13/1/11)
- [Geosciences, Lima Norte](https://mdpi.com/2076-3263/14/6/168)
- [IEEE, colegios y El Niño](https://ieeexplore.ieee.org/document/10372922/)
- Metadatos: [Crossref](https://api.crossref.org) y [OpenAlex](https://api.openalex.org)
