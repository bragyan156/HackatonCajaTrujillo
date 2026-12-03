import { screen } from '@testing-library/react'
import { renderRoute } from '@/test/render'

describe('protected routes', () => {
  it('redirects to /login without a session', async () => {
    renderRoute('/datasets', { session: null })
    expect(await screen.findByRole('heading', { name: /sign in/i })).toBeInTheDocument()
    expect(screen.queryByText('Customers')).not.toBeInTheDocument()
  })

  it('renders the requested page with a session', async () => {
    renderRoute('/datasets')
    expect(await screen.findByText('Customers')).toBeInTheDocument()
  })
})
