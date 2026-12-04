# CAUCE · frontend

Prototipo navegable de riesgo climático y crediticio para Caja Trujillo. Usa React, TypeScript, Vite y Tailwind. No consume el backend: trabaja con datos sintéticos y guarda el estado de demostración en `localStorage`.

## Comandos

En PowerShell, abre la copia de `Documents` y arranca el frontend:

```powershell
cd "C:\Users\chris\Documents\HackatonCajaTrujillo\frontend"
npm install
npm run dev -- --host 127.0.0.1 --port 5173
```

Abre `http://localhost:5173`. Si ya instalaste las dependencias, omite `npm install`. La carpeta de `Desktop` contiene una copia anterior del proyecto.

Para revisar los cambios:

```bash
npm run lint
npm run build
npm run test:e2e
npm run marca
```

`npm run marca` regenera el logo transparente, el favicon y los iconos PWA desde `scripts/assets/logo-origen.png`. El resultado queda en `src/assets/marca` y `public/`.

## Recorrido

- `/dashboard`: estado de la cartera, equipo y clientes prioritarios.
- `/clima`: mapa de calor, predicción por agencia y escenarios de vigilancia.
- `/cartera` y `/cartera/:clienteId`: cartera, expediente y gestión preventiva con evidencias locales.
- `/reportes`: impacto de la muestra y exportación CSV.

El perfil se cambia desde el encabezado. El jefe ve la zona completa; el asesor ve sus clientes y no exporta reportes de zona. El menú ya no incluye Gestiones ni Simulador.

## Límites

Las cifras, ubicaciones y probabilidades son ficticias. El mapa usa OpenStreetMap y necesita conexión. No subas documentación real de clientes. La guía de estilo y el detalle de módulos viven en `../docs`.
