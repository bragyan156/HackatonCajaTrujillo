import { createBrowserRouter, Navigate, type RouteObject } from 'react-router'
import { Cargando } from '@/components/Estados'
import { Dashboard } from '@/features/dashboard/Dashboard'
import { ExpedienteCliente } from '@/features/cartera/ExpedienteCliente'
import { Pendiente } from '@/features/Pendiente'
import { PaginaLogin } from '@/features/auth/PaginaLogin'
import { LayoutInterno } from './layouts/LayoutInterno'
import { RutaProtegida } from './layouts/RutaProtegida'

export const routes: RouteObject[] = [
  { path: '/login', element: <PaginaLogin /> },
  {
    element: <RutaProtegida />,
    HydrateFallback: Cargando,
    children: [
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
          { path: 'datasets', lazy: async () => ({ Component: (await import('@/features/dataset/PaginaDatasets')).PaginaDatasets }) },
          { path: 'datasets/:datasetId', lazy: async () => ({ Component: (await import('@/features/dataset/PaginaDetalleDataset')).PaginaDetalleDataset }) },
          { path: 'sources', lazy: async () => ({ Component: (await import('@/features/source/PaginaFuentes')).PaginaFuentes }) },
          { path: 'extractions', lazy: async () => ({ Component: (await import('@/features/extraction/PaginaExtraccion')).PaginaExtraccion }) },
          { path: 'cleaning', lazy: async () => ({ Component: (await import('@/features/cleaning/PaginaLimpieza')).PaginaLimpieza }) },
          { path: 'training', lazy: async () => ({ Component: (await import('@/features/training/PaginaEntrenamiento')).PaginaEntrenamiento }) },
          { path: 'models', lazy: async () => ({ Component: (await import('@/features/model_registry/PaginaModelos')).PaginaModelos }) },
          { path: 'inference', lazy: async () => ({ Component: (await import('@/features/inference/PaginaInferencia')).PaginaInferencia }) },
          { path: 'jobs', lazy: async () => ({ Component: (await import('@/features/job/PaginaTareas')).PaginaTareas }) },
          { path: 'jobs/:jobId', lazy: async () => ({ Component: (await import('@/features/job/PaginaDetalleTarea')).PaginaDetalleTarea }) },
          { path: '*', element: <Pendiente titulo="Página no encontrada" paso="próximo paso" /> },
        ],
      },
    ],
  },
]

export const createAppRouter = () => createBrowserRouter(routes)
