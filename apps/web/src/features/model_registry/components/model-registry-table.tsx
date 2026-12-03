import { Badge, Button, Card, CardContent, CardHeader, CardTitle } from '@repo/ui'
import type { Model } from '../types'

interface Props {
  models: Model[]
  onChangeStage: (modelId: string, version: number, action: 'promote' | 'archive') => void
}

export function ModelRegistryTable({ models, onChangeStage }: Props) {
  if (models.length === 0)
    return <p className="text-sm text-muted-foreground">No models yet. Train one first.</p>
  return (
    <div className="space-y-4">
      {models.map((model) => (
        <Card key={model.id}>
          <CardHeader>
            <CardTitle>{model.name}</CardTitle>
          </CardHeader>
          <CardContent>
            <ul className="space-y-2">
              {model.versions.map((v) => (
                <li key={v.id} className="flex items-center gap-3 text-sm">
                  <span className="font-medium">{`v${v.version}`}</span>
                  <Badge
                    variant={
                      v.stage === 'production'
                        ? 'success'
                        : v.stage === 'archived'
                          ? 'outline'
                          : 'secondary'
                    }
                  >
                    {v.stage}
                  </Badge>
                  <span className="flex-1 truncate text-muted-foreground">
                    {v.metrics ? JSON.stringify(v.metrics) : ''}
                  </span>
                  <Button
                    size="sm"
                    variant="outline"
                    disabled={v.stage === 'production'}
                    aria-label={`Promote ${model.name} v${v.version}`}
                    onClick={() => onChangeStage(model.id, v.version, 'promote')}
                  >
                    Promote
                  </Button>
                  <Button
                    size="sm"
                    variant="ghost"
                    disabled={v.stage === 'archived'}
                    aria-label={`Archive ${model.name} v${v.version}`}
                    onClick={() => onChangeStage(model.id, v.version, 'archive')}
                  >
                    Archive
                  </Button>
                </li>
              ))}
            </ul>
          </CardContent>
        </Card>
      ))}
    </div>
  )
}
