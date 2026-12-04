import { createBrowserRouter, Navigate } from 'react-router-dom'
import { LayoutInterno } from './layouts/LayoutInterno'
import { RedirigirGestiones } from './RedirigirGestiones'
import { Pendiente } from '@/features/Pendiente'
import { Dashboard } from '@/features/dashboard/Dashboard'
import { ExpedienteCliente } from '@/features/cartera/ExpedienteCliente'
import { Cargando } from '@/components/Estados'

export const router = createBrowserRouter([
  {
    path: '/',
    element: <LayoutInterno />,
    HydrateFallback: Cargando,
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
])
