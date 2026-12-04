import '@testing-library/jest-dom/vitest'
import { cleanup, configure } from '@testing-library/react'
import { afterAll, afterEach, beforeAll } from 'vitest'
import { resetMockDb } from '@/mocks/db'
import { server } from '@/mocks/server'

// jsdom no implementa los métodos del diálogo nativo.
HTMLDialogElement.prototype.showModal = function () { this.open = true }
HTMLDialogElement.prototype.close = function () {
  this.open = false
  this.dispatchEvent(new Event('close'))
}
window.scrollTo = () => {}

// Las pantallas con carga diferida (p. ej. la gestión del expediente) pueden tardar más de 1 s
// cuando la suite corre junto a las demás tareas de turbo; 1 s por defecto daba falsos fallos.
// Queda por debajo del `testTimeout` de vitest.config.ts para que un fallo muestre el DOM y no un timeout.
configure({ asyncUtilTimeout: 10_000 })

beforeAll(() => server.listen({ onUnhandledFrame: 'error' }))
afterEach(() => {
  cleanup()
  server.resetHandlers()
  resetMockDb()
})
afterAll(() => server.close())
