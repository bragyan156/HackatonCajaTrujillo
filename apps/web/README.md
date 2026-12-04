# CAUCE web

La aplicación vive en `apps/web`. Usa React, TypeScript, Tailwind y PWA. El inicio de sesión, la predicción y las evidencias consultan los servicios del monorepo; la cartera y los indicadores todavía usan datos de demostración.

Desde la raíz del repositorio:

```bash
pnpm install
pnpm --filter @repo/web dev
pnpm --filter @repo/web build
pnpm --filter @repo/web test
pnpm --filter @repo/e2e test:e2e
```

Para regenerar el logo y los iconos PWA, ejecuta `pnpm --filter @repo/web marca`. El archivo fuente está en `apps/web/scripts/assets/logo-origen.png`.

El jefe consulta el equipo y los reportes. El asesor consulta sus clientes y registra la gestión desde el expediente en Cartera. Las evidencias se guardan en el servidor, no en el navegador. Usa archivos de demostración, nunca documentación real de clientes.

Consulta `../../docs/modulos-frontend.md` para el detalle de cada vista.
