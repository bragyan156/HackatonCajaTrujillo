import { createBrowserRouter, Navigate, type RouteObject } from 'react-router'
import { CargaInicial } from '@/components/Estados'
import { Dashboard } from '@/features/dashboard/Dashboard'
import { ExpedienteCliente } from '@/features/cartera/ExpedienteCliente'
import { Pendiente } from '@/features/Pendiente'
import { PaginaLogin } from '@/features/auth/PaginaLogin'
import { LayoutInterno } from './layouts/LayoutInterno'
import { RutaProtegida } from './layouts/RutaProtegida'
import { RedirigirGestiones } from './RedirigirGestiones'

export const routes: RouteObject[] = [
  { path: '/login', element: <PaginaLogin /> },
  {
    element: <RutaProtegida />,
    HydrateFallback: CargaInicial,
    children: [
      {
        path: '/',
        element: <LayoutInterno />,
        HydrateFallback: CargaInicial,
        children: [
          { index: true, element: <Navigate to="/dashboard" replace /> },
          { path: 'dashboard', element: <Dashboard /> },
          { path: 'clima', lazy: async () => ({ Component: (await import('@/features/clima/MonitorRiesgos')).MonitorRiesgos }) },
          { path: 'mapa', element: <Navigate to="/clima#mapa-calor" replace /> },
          { path: 'escenarios', element: <Navigate to="/clima#vigilancia" replace /> },
          { path: 'cartera', lazy: async () => ({ Component: (await import('@/features/cartera/Cartera')).Cartera }) },
          { path: 'cartera/:clienteId', element: <ExpedienteCliente /> },
          { path: 'gestiones', element: <RedirigirGestiones /> },
          { path: 'reportes', lazy: async () => ({ Component: (await import('@/features/reportes/Reportes')).Reportes }) },
          { path: '*', element: <Pendiente titulo="Página no encontrada" /> },
        ],
      },
    ],
  },
]

export const createAppRouter = () => createBrowserRouter(routes)
