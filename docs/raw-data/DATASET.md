# Dataset para entrenar: riesgo por lluvias, distrito × mes

El módulo `core.modules.risk_dataset` limpia los crudos de `data/raw/` (sin modificarlos) y arma
una tabla lista para entrenar.

```powershell
pnpm raw:ingest       # 1. datos crudos (ver MANUAL.md)
pnpm dataset:build    # 2. limpieza y variables
```

Sin pnpm: `python -m uv run --package worker python -m worker.build_risk_dataset`.

## Salida

`data/processed/risk_dataset/<YYYY-MM-DD>/`

| Archivo | Contenido |
|---|---|
| `dataset.parquet` | Una fila por distrito y mes (1.891 distritos, 2003-01 a 2025-12, ~522 mil filas) |
| `features.json` | Descripción de cada columna, archivos crudos usados y notas de limpieza |
| `README.md` | Resumen: filas, positivos, partición y notas |

## Columnas

- **Objetivo** `emergencia_lluvias`: 1 si INDECI registró al menos una emergencia por lluvia
  intensa, inundación, huayco, deslizamiento, derrumbe de cerro o erosión en ese distrito y mes.
- **Identificación (texto, no son variables)**: `ubigeo`, `departamento`, `provincia`, `distrito`,
  `periodo` (`YYYY-MM`), `split`.
- **52 variables numéricas**: calendario, lluvia PISCOp (mes, rezagos, acumulado 3 meses, normal
  1991-2020 y anomalía), ICEN (mes, rezagos, Niño costero), historial del distrito (solo meses
  anteriores), riesgo y exposición del CENEPRED, pobreza y desnutrición, ubicación, altitud y región.

## Decisiones de limpieza

- INDECI: separador `;`, codificación latina, ubigeo como texto de 6 dígitos, meses en texto → número,
  peligros sin tildes ni mayúsculas inconsistentes. Se descartan peligros no relacionados con lluvias
  (incendios, sismos, heladas...).
- Lluvia por distrito: promedio de las celdas de 0,1° cuyo centro cae dentro del polígono (HDX).
  Distritos pequeños o sin polígono: celda más cercana a su centro o a sus colegios.
- CENEPRED: tablas con encabezado de 3 filas, leídas por posición y verificando las etiquetas; si
  cambia el formato el proceso falla con un mensaje claro en vez de leer mal.
- Variables de historial y rezagos solo usan meses anteriores: no hay fuga de información.
- Partición temporal en `split`: train 2003-2019, valid 2020-2022, test 2023-2025.

## Cuidado al modelar

- Los registros de INDECI crecen desde 2021 (más reporte, no solo más eventos): la tasa de
  positivos pasa de ~5 % a 15-20 %. Evalúa con la partición temporal, no con una al azar.
- El CENEPRED describe el riesgo actual (2026): se usa como atributo fijo de cada distrito.
- El ICEN de un mes es una media móvil centrada que se publica después; para pronóstico en tiempo
  real usa `icen_lag1`/`icen_lag2`.
- Referencia: un `HistGradientBoostingClassifier` sin ajustar logra AUC 0,86 en valid y test.
