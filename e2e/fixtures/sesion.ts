import { test as base, expect, type Browser, type BrowserContext, type Page } from '@playwright/test'

const BASE_URL = process.env.E2E_BASE_URL ?? 'http://localhost:5173'

type Credenciales = { email: string; password: string }
type Estado = Awaited<ReturnType<BrowserContext['storageState']>>

const jefe: Credenciales = {
  email: process.env.E2E_EMAIL ?? '',
  password: process.env.E2E_PASSWORD ?? '',
}
const asesor: Credenciales = {
  email: process.env.E2E_ANALYST_EMAIL ?? '',
  password: process.env.E2E_ANALYST_PASSWORD ?? '',
}

/** Signs in through the real /login form. */
export async function iniciarSesion(page: Page, { email, password }: Credenciales) {
  await page.goto('/login')
  await page.getByLabel('Correo').fill(email)
  await page.getByLabel('Contraseña').fill(password)
  await page.getByRole('button', { name: 'Iniciar sesión' }).click()
  await expect(page).not.toHaveURL(/\/login/)
}

async function estadoDeSesion(browser: Browser, credenciales: Credenciales): Promise<Estado> {
  const context = await browser.newContext({ baseURL: BASE_URL })
  await iniciarSesion(await context.newPage(), credenciales)
  const estado = await context.storageState()
  await context.close()
  return estado
}

type DePrueba = { paginaAsesor: Page }
type DeWorker = { sesionJefe: Estado; sesionAsesor: Estado }

/**
 * `page` is already signed in as the admin (jefe profile). `paginaAsesor` is a
 * second page signed in as an analyst (asesor profile). Credentials come from
 * E2E_EMAIL/E2E_PASSWORD and E2E_ANALYST_EMAIL/E2E_ANALYST_PASSWORD.
 */
export const test = base.extend<DePrueba, DeWorker>({
  sesionJefe: [
    async ({ browser }, use) => {
      if (!jefe.password) throw new Error('E2E_EMAIL and E2E_PASSWORD are required')
      await use(await estadoDeSesion(browser, jefe))
    },
    { scope: 'worker' },
  ],
  sesionAsesor: [
    async ({ browser }, use) => {
      if (!asesor.password) throw new Error('E2E_ANALYST_EMAIL and E2E_ANALYST_PASSWORD are required')
      await use(await estadoDeSesion(browser, asesor))
    },
    { scope: 'worker' },
  ],
  context: async ({ browser, baseURL, sesionJefe }, use) => {
    const context = await browser.newContext({ baseURL, storageState: sesionJefe })
    await use(context)
    await context.close()
  },
  paginaAsesor: async ({ browser, baseURL, sesionAsesor }, use) => {
    const context = await browser.newContext({ baseURL, storageState: sesionAsesor })
    await use(await context.newPage())
    await context.close()
  },
})

export { expect }
