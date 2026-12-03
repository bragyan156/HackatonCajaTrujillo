import { render, screen } from '@testing-library/react'
import { Badge } from './badge'
import { Button } from './button'
import { cn } from '../lib/utils'

describe('@repo/ui', () => {
  it('renders a button with its label and variant classes', () => {
    render(<Button variant="destructive">Delete</Button>)
    const button = screen.getByRole('button', { name: 'Delete' })
    expect(button).toBeInTheDocument()
    expect(button.className).toContain('bg-destructive')
  })

  it('renders a badge', () => {
    render(<Badge variant="success">ok</Badge>)
    expect(screen.getByText('ok')).toBeInTheDocument()
  })

  it('cn merges conflicting tailwind classes', () => {
    expect(cn('px-2', 'px-4')).toBe('px-4')
  })
})
