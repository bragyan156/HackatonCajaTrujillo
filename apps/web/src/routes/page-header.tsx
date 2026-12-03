import type { ReactNode } from 'react'

export function PageHeader({
  title,
  description,
  children,
}: {
  title: string
  description?: string
  children?: ReactNode
}) {
  return (
    <div className="flex items-start justify-between gap-4">
      <div>
        <h1 className="text-2xl font-semibold tracking-tight">{title}</h1>
        {description ? <p className="text-sm text-muted-foreground">{description}</p> : null}
      </div>
      {children}
    </div>
  )
}

export function QueryState({ isPending, error }: { isPending: boolean; error: unknown }) {
  if (isPending) return <p className="text-sm text-muted-foreground">Loading...</p>
  if (error)
    return (
      <p className="text-sm text-destructive">
        {error instanceof Error ? error.message : 'Failed to load'}
      </p>
    )
  return null
}
