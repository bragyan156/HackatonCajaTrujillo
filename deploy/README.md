# Despliegue: Vercel (web) + VPS (API)

```
Navegador ──https──▶ <proyecto>.vercel.app             (apps/web, archivos estáticos)
Navegador ──https──▶ cauce-caja.duckdns.org (Caddy) ──▶ uvicorn 127.0.0.1:8001 (cauce-api)
                                                             └──▶ Supabase (Postgres, Auth, Storage)
```

La web llama a la API directamente (`VITE_API_URL`). La API usa tokens Bearer de Supabase, no cookies,
así que basta con CORS (`API_CORS_ORIGINS`). El OCR de evidencias corre dentro de la petición
(`JOB_QUEUE_BACKEND=inline`): no hay Redis ni worker en producción.

| Archivo                   | En el VPS                                                               | Para qué                                              |
| ------------------------- | ----------------------------------------------------------------------- | ----------------------------------------------------- |
| `vps/cauce-api.service`   | `/etc/systemd/system/cauce-api.service`                                 | Servicio de la API (usuario `cauce`, 127.0.0.1:8001)  |
| `vps/cauce.caddy`         | `/etc/caddy/cauce.caddy` (importado al final de `/etc/caddy/Caddyfile`) | HTTPS automático y proxy a la API                     |
| `vps/cauce-actualizar.sh` | `/usr/local/bin/cauce-actualizar`                                       | Pull, dependencias, reinicio y health                 |
| `vps/api.env.example`     | `/etc/cauce/api.env` (root:cauce, 640)                                  | Variables de la API; los secretos solo en el servidor |
| `../apps/web/vercel.json` | —                                                                       | Build de Vercel, rutas de la SPA y cabeceras          |

## VPS (ya hecho una vez)

- Ubuntu 24.04, acceso `ssh root@185.183.52.37`. Comparte el servidor con otras apps (irrital, n8n):
  no tocar sus bloques de Caddy ni el puerto 8000. Respaldo del Caddyfile: `/etc/caddy/Caddyfile.antes-cauce`.
- DuckDNS: `cauce-caja.duckdns.org` → 185.183.52.37 (IP fija, no hace falta el token).
- Código en `/opt/cauce/app` (clon del repo, usuario de sistema `cauce`); venv con
  `uv sync --frozen --no-dev --package api` (Python 3.12 gestionado por uv).
- Modelos: `data/` no está en git. Se copian por scp `data/models/` y, de `data/experiments/pronostico/h*/<fecha>/`,
  solo `results.csv` y `shap_top15.csv` (los usa `/credit-risk/models`). Si se reentrena, volver a copiarlos.
- La cartera y el pronóstico se leen de Supabase (`DATA_SOURCE=database`); la API los precarga al arrancar
  (~20 s) y los refresca cada 300 s.

## Día a día

```bash
ssh root@185.183.52.37
cauce-actualizar            # actualiza la rama desplegada
cauce-actualizar main       # cambia a otra rama (por ejemplo, tras mergear dev a main)
journalctl -u cauce-api -f  # logs
nano /etc/cauce/api.env && systemctl restart cauce-api   # cambiar variables
```

Migraciones: `cauce-actualizar` no las aplica. Las nuevas se aplican antes en Supabase
(`supabase/migrations/`).

## Vercel

1. **Add New → Project** → importar el repo. **Root Directory**: `apps/web` (Vercel instala el monorepo
   desde la raíz). Build y salida vienen de `apps/web/vercel.json`.
2. Variables (Production):
   - `VITE_API_URL=https://cauce-caja.duckdns.org`
   - `VITE_SUPABASE_URL=https://qafaftikidetlbdhkdnc.supabase.co`
   - `VITE_SUPABASE_ANON_KEY=<publishable key de Supabase>`
   - `ENABLE_EXPERIMENTAL_COREPACK=1` (usa el pnpm fijado en `package.json`)
3. **Settings → Git → Production Branch**: la rama que se despliega (`main`).
4. Añadir la URL de producción (`https://<proyecto>.vercel.app`) a `API_CORS_ORIGINS` en
   `/etc/cauce/api.env` y `systemctl restart cauce-api`. Las URL de _preview_ tienen otro origen y la API
   las rechaza salvo que se añadan también.
