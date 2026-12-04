# Datos crudos: descarga y fuentes manuales

El módulo `core.modules.raw_ingestion` descarga las fuentes públicas y las guarda **sin modificar**:

```
data/raw/
  <fuente>/<YYYY-MM-DD>/<archivo>   # ZIP y NetCDF sin descomprimir
  manifest.csv                      # fuente, URL, fecha, tamaño, sha256, licencia, método
  _inbox/<fuente>/                  # aquí van los archivos bajados a mano
  _staging/                         # descargas en curso (se limpia sola)
```

`data/` está en `.gitignore`: los crudos (~175 MB) no se versionan; se regeneran con el comando.

## Cómo correrlo

```powershell
pnpm raw:ingest                                   # todas las fuentes
pnpm raw:ingest -- --list                         # ver el catálogo
pnpm raw:ingest -- --only enfen_icen              # solo algunas
```

Sin pnpm: `uv run --package worker python -m worker.raw_ingest` (o `python -m uv run ...`).

- Si una fuente falla, se avisa con `[ERROR]` y se sigue con la siguiente. El comando termina con código 1.
- Al volver a correrlo, un archivo con el mismo sha256 no se duplica (`[=]`). Si el contenido
  cambió, se guarda la nueva versión en la carpeta de la fecha y se agrega una fila al manifiesto.
- Controles: tamaño > 0 bytes; columnas esperadas en los CSV de INDECI (separador `;`,
  codificación latina); formato de `ICEN.txt` (líneas `%` = comentarios, luego `año mes valor`).
  Las descargas se verifican contra `Content-Length` y se reintentan ante errores 5xx o de red.

## Catálogo

| Clave | Fuente | Método |
|---|---|---|
| `indeci_emergencias_2003_2025` | INDECI, emergencias 2003-2025 por distrito | manual |
| `indeci_emergencias_2026_s1` | INDECI, emergencias 2026 primer semestre | manual |
| `indeci_diccionario` | INDECI, diccionario de datos | manual |
| `enfen_icen` | ENFEN/IGP, ICEN mensual desde 1950 | auto (URL) |
| `senamhi_piscop_mensual` | SENAMHI PISCOp v3.0 mensual (NetCDF) | auto (API Figshare) |
| `cenepred_escenario_nino_lluvias` | CENEPRED, inundaciones y movimientos en masa por El Niño | auto (URL) |
| `cenepred_escenario_lluvias_verano_2027` | CENEPRED, lluvias verano 2027 | auto (URL) |
| `cenepred_escenario_deficit_hidrico` | CENEPRED, déficit hídrico 2026-27 | auto (URL) |
| `hdx_limites_administrativos_shp` | IGN vía HDX, límites (shapefile) | auto (API HDX) |
| `hdx_limites_administrativos_tabla` | IGN vía HDX, códigos y nombres (xlsx) | auto (API HDX) |

El catálogo vive en `packages/core/src/core/modules/raw_ingestion/domain/catalog.py`.

## Fuentes manuales

### INDECI (obligatoria)

`datosabiertos.gob.pe` está detrás de un firewall que bloquea las descargas automáticas
(responde HTTP 418). No se evade: se baja a mano.

1. Abre en el navegador:
   - https://www.datosabiertos.gob.pe/sites/default/files/BD_2003-2025_EMERGENCIAS.csv
   - https://www.datosabiertos.gob.pe/sites/default/files/BD_2026_Semestre_I.csv
   - https://www.datosabiertos.gob.pe/sites/default/files/Diccionario%20de%20datos_9.xlsx
2. Copia los archivos, sin abrirlos ni editarlos, a `data/raw/_inbox/indeci/` con su nombre original.
3. Corre `pnpm raw:ingest`. Se validan, se mueven a `data/raw/indeci/<fecha>/` y se registran
   con `method=manual`. Si un archivo no pasa el control, queda en el inbox.

Para actualizar (por ejemplo, cuando salga el segundo semestre de 2026), repite los pasos; si el
archivo nuevo es idéntico, no se duplica.

Notas para leerlos: separador `;`, codificación `cp1252`/latin-1, y el código de distrito
(`COD. DISTRITO` en 2003-2025, `COD_UBIGEO` en 2026) debe leerse como texto, por los ceros iniciales.

### Opcionales (no se automatizan)

- **Estaciones SENAMHI** (https://www.senamhi.gob.pe/mapas/mapa-estaciones-2/): piden
  verificación humana. Solo sirven para validar PISCO. Guarda lo que bajes en
  `data/raw/senamhi/<fecha>/` y anótalo aquí.
- **Datos históricos SENAMHI**: piden un código y aceptar términos; la persona que los acepta
  hace la descarga.
- **Comunicados oficiales ENFEN (PDF)**: el sitio rechaza descargas automáticas. Copia a mano
  el estado de alerta por fecha a `data/raw/enfen/comunicados.csv` (`fecha,estado,url`).

## Licencias

La licencia de cada archivo va en `manifest.csv`. La API de Figshare no declara licencia para
PISCOp: cita el DOI `10.6084/m9.figshare.32411886` y la fuente (SENAMHI). Límites
administrativos: CC BY-IGO (IGN vía HDX).
