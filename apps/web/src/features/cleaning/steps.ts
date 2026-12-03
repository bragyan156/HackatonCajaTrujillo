import type { CleaningStep } from './types'

export function addStep(steps: CleaningStep[], step: CleaningStep): CleaningStep[] {
  return [...steps, step]
}

export function removeStep(steps: CleaningStep[], index: number): CleaningStep[] {
  return steps.filter((_, i) => i !== index)
}

/** Moves the step at `index` by `delta` positions (-1 up, +1 down); out-of-range moves are no-ops. */
export function moveStep(steps: CleaningStep[], index: number, delta: -1 | 1): CleaningStep[] {
  const target = index + delta
  const current = steps[index]
  const other = steps[target]
  if (!current || !other) return steps
  const next = [...steps]
  next[index] = other
  next[target] = current
  return next
}
