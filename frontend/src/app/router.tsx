import { createBrowserRouter, Navigate } from 'react-router-dom'
import { LayoutInterno } from './layouts/LayoutInterno'
import { Pendiente } from '@/features/Pendiente'
import { Login } from '@/features/auth/Login'
import { Dashboard } from '@/features/dashboard/Dashboard'
import { ExpedienteCliente } from '@/features/cartera/ExpedienteCliente'
import { Cargando } from '@/components/Estados'

export const router = createBrowserRouter([
  { path: '/login', element: <Login /> },
  {
    path: '/',
    element: <LayoutInterno />,
    HydrateFallback: Cargando,
    children: [
      { index: true, element: <Navigate to="/dashboard" replace /> },
      { path: 'dashboard', element: <Dashboard /> },
      { path: 'clima', lazy: async () => ({ Component: (await import('@/features/clima/MonitorRiesgos')).MonitorRiesgos }) },
      { path: 'mapa', element: <Navigate to="/clima#mapa-calor" replace /> },
      { path: 'escenarios', lazy: async () => ({ Component: (await import('@/features/escenarios/Simulador')).Simulador }) },
      { path: 'cartera', lazy: async () => ({ Component: (await import('@/features/cartera/Cartera')).Cartera }) },
      { path: 'cartera/:clienteId', element: <ExpedienteCliente /> },
      { path: 'gestiones', lazy: async () => ({ Component: (await import('@/features/gestiones/Gestiones')).Gestiones }) },
      { path: 'reportes', lazy: async () => ({ Component: (await import('@/features/reportes/Reportes')).Reportes }) },
      { path: '*', element: <Pendiente titulo="Página no encontrada" paso="próximo paso" /> },
    ],
  },
])
