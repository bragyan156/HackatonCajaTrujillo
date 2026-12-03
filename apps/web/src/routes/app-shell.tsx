import { Badge, Button, cn } from '@repo/ui'
import {
  Activity,
  BrainCircuit,
  Camera,
  ChartColumn,
  Database,
  DatabaseZap,
  Eraser,
  FlaskConical,
  Menu,
  Play,
  Boxes,
  LogOut,
} from 'lucide-react'
import type { ReactNode } from 'react'
import { NavLink } from 'react-router'
import { useAuth } from '@/features/auth/hooks/auth-context'
import { useMe } from '@/features/auth/hooks/use-me'
import { useUiStore } from '@/stores/ui-store'

const NAV = [
  { to: '/datasets', label: 'Datasets', icon: Database },
  { to: '/sources', label: 'Sources', icon: DatabaseZap },
  { to: '/extractions', label: 'Extraction', icon: FlaskConical },
  { to: '/cleaning', label: 'Cleaning', icon: Eraser },
  { to: '/training', label: 'Training', icon: BrainCircuit },
  { to: '/models', label: 'Models', icon: Boxes },
  { to: '/inference', label: 'Inference', icon: Play },
  { to: '/evidence', label: 'Evidence', icon: Camera, end: true },
  { to: '/evidence/summary', label: 'Evidence summary', icon: ChartColumn },
  { to: '/jobs', label: 'Jobs', icon: Activity },
]

export function AppShell({ children }: { children: ReactNode }) {
  const { signOut } = useAuth()
  const me = useMe()
  const sidebarOpen = useUiStore((s) => s.sidebarOpen)
  const toggleSidebar = useUiStore((s) => s.toggleSidebar)
  return (
    <div className="flex min-h-screen">
      {sidebarOpen ? (
        <aside className="w-56 shrink-0 border-r bg-card p-4">
          <div className="mb-6 text-lg font-semibold">CajaTrujillo</div>
          <nav aria-label="Main" className="space-y-1">
            {NAV.map(({ to, label, icon: Icon, ...rest }) => (
              <NavLink
                key={to}
                to={to}
                end={'end' in rest ? rest.end : false}
                className={({ isActive }) =>
                  cn(
                    'flex items-center gap-2 rounded-md px-3 py-2 text-sm hover:bg-accent',
                    isActive && 'bg-accent font-medium',
                  )
                }
              >
                <Icon className="size-4" />
                {label}
              </NavLink>
            ))}
          </nav>
        </aside>
      ) : null}
      <div className="flex min-w-0 flex-1 flex-col">
        <header className="flex items-center gap-3 border-b px-6 py-3">
          <Button size="icon" variant="ghost" aria-label="Toggle sidebar" onClick={toggleSidebar}>
            <Menu className="size-4" />
          </Button>
          <div className="flex-1" />
          {me.data ? (
            <span className="flex items-center gap-2 text-sm text-muted-foreground">
              {me.data.email} <Badge variant="secondary">{me.data.role}</Badge>
            </span>
          ) : null}
          <Button size="sm" variant="outline" onClick={() => void signOut()}>
            <LogOut className="size-4" /> Sign out
          </Button>
        </header>
        <main className="flex-1 space-y-6 p-6">{children}</main>
      </div>
    </div>
  )
}
