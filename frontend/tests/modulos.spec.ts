import { expect, test, type Page } from '@playwright/test'

async function elegir(page: Page, etiqueta: string, opcion: string) {
  await page.getByRole('combobox', { name: etiqueta, exact: true }).click()
  await page.getByRole('option', { name: opcion, exact: true }).click()
}

test('módulos navegables sin pantallas pendientes y sin desbordamiento móvil', async ({ page }) => {
  await page.setViewportSize({ width: 390, height: 844 })
  const errores: string[] = []
  page.on('pageerror', (error) => errores.push(error.message))
  for (const [ruta, titulo] of [
    ['/clima', 'Monitor de riesgos'],
    ['/mapa', 'Monitor de riesgos'],
    ['/cartera', 'Cartera'],
    ['/reportes', 'Reportes e impacto'],
  ]) {
    await page.goto(ruta)
    await expect(page.getByRole('heading', { name: titulo, exact: true })).toBeVisible()
    await expect(page.getByText('Módulo por construir')).toHaveCount(0)
    expect(await page.evaluate(() => document.documentElement.scrollWidth <= window.innerWidth)).toBe(true)
  }
  expect(errores).toEqual([])
})

test('cartera: búsqueda, filtros y acceso al expediente', async ({ page }) => {
  await page.goto('/cartera')
  await page.getByRole('textbox', { name: 'Buscar negocio o cliente' }).fill('Santa Rosa')
  await expect(page.getByRole('table').getByText('Bodega Santa Rosa', { exact: true })).toBeVisible()
  await page.getByRole('textbox', { name: 'Buscar negocio o cliente' }).fill('sin-coincidencias')
  await expect(page.getByText('Sin clientes para estos filtros')).toBeVisible()
  await page.getByRole('button', { name: 'Restablecer filtros' }).click()
  await elegir(page, 'Riesgo de cartera', 'Crítico')
  await expect(page.getByRole('table').getByRole('row')).toHaveCount(4)
  await expect(page.getByRole('table').getByRole('columnheader').allTextContents()).resolves.toEqual([
    'Negocio', 'Lugar', 'Asesor', 'Deuda pendiente', 'Expediente',
  ])
  await page.getByRole('button', { name: 'Abrir expediente de Bodega Santa Rosa' }).click()
  await expect(page).toHaveURL(/\/cartera\?riesgo=critico&cliente=CL-004821$/)
  const panel = page.getByRole('dialog', { name: 'Bodega Santa Rosa' })
  await expect(panel.getByText('Expediente · CL-004821')).toBeVisible()
  await expect(panel.getByRole('tab', { name: 'Historial' })).toHaveCount(0)
  await panel.getByRole('tab', { name: 'Deuda', exact: true }).click()
  await expect(panel.getByRole('tab', { name: 'Deuda', exact: true })).toHaveAttribute('aria-selected', 'true')
  await expect(panel.getByRole('heading', { name: 'Estado de la deuda' })).toBeVisible()
  await expect(panel).toContainText('Al día')
  await expect(panel).toContainText('En 4 días')
  await expect(panel.getByText('Ingresos mensuales estimados')).toHaveCount(0)
  await panel.getByRole('button', { name: 'Cerrar panel' }).click()
  await expect(panel).toHaveCount(0)
  await expect(page).toHaveURL(/\/cartera\?riesgo=critico$/)
  await expect(page.getByRole('combobox', { name: 'Riesgo de cartera' })).toHaveText('Crítico')
  await page.getByRole('button', { name: 'Abrir expediente de Bodega Santa Rosa' }).click()
  await panel.getByRole('tab', { name: 'Gestión', exact: true }).click()
  await panel.getByRole('textbox', { name: 'Observación' }).fill('Contacto desde el expediente.')
  await panel.getByRole('button', { name: 'Guardar registro' }).click()
  await expect(panel.getByRole('status')).toHaveText('Contacto registrado')
  await expect(page).toHaveURL(/\/cartera\?riesgo=critico&cliente=CL-004821$/)
  await expect(panel.getByRole('region', { name: 'Gestión de Bodega Santa Rosa' }).getByText('Contacto desde el expediente.')).toBeVisible()
  await panel.getByRole('button', { name: 'Cerrar panel' }).click()
  await page.getByRole('button', { name: 'Abrir expediente de Bodega Santa Rosa' }).click()
  await panel.getByRole('tab', { name: 'Gestión', exact: true }).click()
  await expect(panel.getByText('Contacto desde el expediente.')).toBeVisible()
})

test('la cartera abre el expediente desde el móvil y permite cerrar con Escape', async ({ page }) => {
  await page.setViewportSize({ width: 390, height: 844 })
  await page.goto('/cartera?agencia=Chep%C3%A9n')
  await page.getByRole('button', { name: 'Abrir expediente de Transportes El Sol' }).click()
  const panel = page.getByRole('dialog', { name: 'Transportes El Sol' })
  await expect(panel).toBeVisible()
  await expect(panel).toHaveCSS('width', '390px')
  await expect(panel.getByRole('tab', { name: 'Deuda' })).toBeVisible()
  await expect(panel.getByRole('tab', { name: 'Gestión', exact: true })).toBeVisible()
  await page.keyboard.press('Escape')
  await expect(panel).toHaveCount(0)
  await expect(page).toHaveURL(/\/cartera\?agencia=Chep/)
  await expect(page.getByRole('button', { name: 'Abrir expediente de Transportes El Sol' })).toBeFocused()
})

test('gestión completa: contacto, evidencia, alternativa, cierre y persistencia', async ({ page }) => {
  await page.goto('/cartera?cliente=CL-004821&tab=gestion')
  const detalle = page.getByRole('region', { name: 'Gestión de Bodega Santa Rosa' })
  await detalle.getByRole('textbox', { name: 'Observación', exact: true }).fill('Contacto preventivo realizado. Cliente confirma continuidad del negocio.')
  await detalle.getByRole('button', { name: 'Guardar registro' }).click()
  await expect(detalle.getByRole('status')).toHaveText('Contacto registrado')
  await detalle.getByRole('tab', { name: /^Evidencias/ }).click()
  await detalle.getByLabel('Adjuntar evidencia', { exact: true }).setInputFiles({ name: 'ventas-demo.pdf', mimeType: 'application/pdf', buffer: Buffer.from('%PDF-1.4\nArchivo de prueba del flujo local') })
  await expect(detalle.getByText('ventas-demo.pdf', { exact: true })).toBeVisible()
  await detalle.getByRole('button', { name: 'Validar evidencia' }).click()
  await expect(detalle.getByText('Validada por el asesor')).toBeVisible()
  await detalle.getByRole('tab', { name: 'Alternativas', exact: true }).click()
  await elegir(page, 'Alternativa propuesta', 'Evaluar reprogramación')
  await detalle.getByRole('textbox', { name: 'Observación', exact: true }).fill('Evaluar alivio temporal tras revisión de ingresos.')
  await detalle.getByRole('button', { name: 'Guardar registro' }).click()
  await expect(detalle.getByRole('status')).toHaveText('Alternativa propuesta')
  await detalle.getByRole('tab', { name: 'Actividad', exact: true }).click()
  await elegir(page, 'Acción de gestión', 'Registrar seguimiento')
  await detalle.getByRole('textbox', { name: 'Observación', exact: true }).fill('Revisar el próximo compromiso de pago.')
  await detalle.getByLabel('Próxima revisión', { exact: true }).fill('2099-01-15')
  await detalle.getByRole('button', { name: 'Guardar registro' }).click()
  await expect(detalle.getByRole('status')).toHaveText('Seguimiento registrado')
  await elegir(page, 'Acción de gestión', 'Cerrar gestión')
  await detalle.getByRole('textbox', { name: 'Observación', exact: true }).fill('Seguimiento finalizado por revisión humana.')
  await detalle.getByRole('button', { name: 'Guardar registro' }).click()
  await expect(detalle.getByRole('status')).toHaveText('Gestión cerrada')
  await page.reload()
  await expect(detalle.getByRole('combobox', { name: 'Acción de gestión' })).toHaveText('Reabrir gestión')
  await detalle.getByRole('tab', { name: /^Evidencias/ }).click()
  await expect(detalle.getByText('ventas-demo.pdf', { exact: true })).toBeVisible()
  await detalle.getByRole('tab', { name: 'Actividad', exact: true }).click()
  await detalle.getByRole('textbox', { name: 'Observación', exact: true }).fill('Nueva señal de tensión. Retomar evaluación.')
  await detalle.getByRole('button', { name: 'Guardar registro' }).click()
  await expect(detalle.getByRole('status')).toHaveText('Gestión reabierta')
  await expect(detalle.getByRole('listitem').filter({ hasText: 'Gestión reabierta' })).toBeVisible()
})

test('la deuda muestra el atraso registrado sin inventar pagos', async ({ page }) => {
  await page.goto('/cartera')
  await page.getByRole('button', { name: 'Abrir expediente de Granja Avícola Santa Ana' }).click()
  const panel = page.getByRole('dialog', { name: 'Granja Avícola Santa Ana' })
  await panel.getByRole('tab', { name: 'Deuda', exact: true }).click()
  await expect(panel).toContainText('En atraso')
  await expect(panel).toContainText('En 9 días')
  await expect(panel).toContainText('Esta muestra no incluye cronogramas ni movimientos de pago.')
  await expect(panel.getByRole('tab', { name: 'Historial' })).toHaveCount(0)
})

test('evidencias: rechaza formatos no admitidos sin guardar un archivo', async ({ page }) => {
  await page.goto('/cartera?cliente=CL-004821&tab=gestion')
  await page.getByRole('tab', { name: /^Evidencias/ }).click()
  await page.getByLabel('Adjuntar evidencia', { exact: true }).setInputFiles({ name: 'programa.exe', mimeType: 'application/octet-stream', buffer: Buffer.from('no válido') })
  await expect(page.getByRole('alert')).toHaveText('Usa una imagen JPG, PNG o un PDF.')
  await expect(page.getByText('programa.exe')).toHaveCount(0)
})

test('un aviso de evidencia abre el archivo pendiente en el expediente', async ({ page }) => {
  await page.goto('/cartera?cliente=CL-004821&tab=gestion')
  await page.getByRole('tab', { name: /^Evidencias/ }).click()
  await page.getByLabel('Adjuntar evidencia', { exact: true }).setInputFiles({
    name: 'ventas-demo.pdf',
    mimeType: 'application/pdf',
    buffer: Buffer.from('%PDF-1.4\nArchivo de prueba'),
  })
  await expect(page.getByText('ventas-demo.pdf', { exact: true })).toBeVisible()
  await page.goto('/dashboard')
  await page.getByRole('button', { name: /Notificaciones/ }).click()
  await page.getByRole('dialog', { name: 'Notificaciones' }).getByRole('link', { name: /evidencia por revisar/ }).click()
  await expect(page).toHaveURL(/\/cartera\?cliente=CL-004821&tab=gestion&seccion=evidencias$/)
  await expect(page.getByRole('tab', { name: /^Evidencias/ })).toHaveAttribute('aria-selected', 'true')
  await expect(page.getByRole('button', { name: 'Validar evidencia' })).toBeVisible()
})

test('las rutas retiradas llevan al monitor y al expediente sin mostrar módulos antiguos', async ({ page }) => {
  await page.goto('/escenarios')
  await expect(page).toHaveURL(/\/clima#vigilancia$/)
  const menu = page.getByRole('complementary', { name: 'Menú lateral' })
  await expect(menu.getByRole('link', { name: 'Simulador' })).toHaveCount(0)
  await expect(menu.getByRole('link', { name: 'Gestiones' })).toHaveCount(0)
  await page.goto('/gestiones?cliente=CL-004821&tab=evidencias')
  await expect(page).toHaveURL(/\/cartera\?cliente=CL-004821&tab=gestion&seccion=evidencias$/)
  await expect(page.getByRole('dialog', { name: 'Bodega Santa Rosa' }).getByRole('tab', { name: /^Evidencias/ })).toHaveAttribute('aria-selected', 'true')
})

test('el asesor consulta su cartera y no exporta reportes de zona', async ({ page }) => {
  await page.goto('/cartera')
  await page.getByRole('combobox', { name: 'Perfil', exact: true }).selectOption('asesor')
  await expect(page.getByRole('table').getByText('Bodega Santa Rosa', { exact: true })).toBeVisible()
  await expect(page.getByRole('table').getByText('Transportes El Sol', { exact: true })).toHaveCount(0)
  await page.goto('/cartera/CL-007340')
  await page.getByRole('combobox', { name: 'Perfil', exact: true }).selectOption('asesor')
  await expect(page.getByRole('heading', { name: 'Expediente no encontrado' })).toBeVisible()
  await page.goto('/reportes')
  await page.getByRole('combobox', { name: 'Perfil', exact: true }).selectOption('asesor')
  await expect(page).toHaveURL(/\/dashboard$/)
  await expect(page.getByRole('button', { name: 'Exportar CSV' })).toHaveCount(0)
})

test('reportes genera un archivo CSV descargable', async ({ page }) => {
  await page.goto('/reportes')
  const descarga = page.waitForEvent('download')
  await page.getByRole('button', { name: 'Exportar CSV' }).click()
  const archivo = await descarga
  expect(archivo.suggestedFilename()).toMatch(/^cauce-cartera-.*\.csv$/)
  const stream = await archivo.createReadStream()
  const chunks: Buffer[] = []
  for await (const chunk of stream!) chunks.push(Buffer.from(chunk))
  const csv = Buffer.concat(chunks).toString('utf8')
  expect(csv).toContain('Bodega Santa Rosa')
  expect(csv).toContain('saldo_pen')
  expect(csv.split('\r\n')).toHaveLength(9)
})

test('el monitor ofrece la cartera desde un escenario de vigilancia', async ({ page }) => {
  await page.goto('/clima')
  await page.getByRole('button', { name: /Lluvias estacionales en Lambayeque/ }).click()
  const panel = page.getByRole('dialog', { name: 'Lluvias estacionales en Lambayeque' })
  await panel.getByRole('link', { name: 'Ver cartera', exact: true }).click()
  await expect(page).toHaveURL(/\/cartera$/)
  await expect(page.getByRole('heading', { name: 'Cartera', exact: true })).toBeVisible()
})

test('la predicción enlaza la cartera de la agencia', async ({ page }) => {
  await page.goto('/clima')
  await elegir(page, 'Consultar agencia', 'Chepén')
  await page.getByRole('link', { name: 'Ver cartera de la agencia' }).click()
  await expect(page).toHaveURL(/\/cartera\?agencia=Chep/)
  await expect(page.getByRole('combobox', { name: 'Agencia de cartera' })).toHaveText('Chepén')
  await expect(page.getByRole('table').getByText('Transportes El Sol', { exact: true })).toBeVisible()
  await expect(page.getByRole('table').getByText('Bodega Santa Rosa', { exact: true })).toHaveCount(0)

  await page.getByRole('button', { name: 'Abrir expediente de Transportes El Sol' }).click()
  await page.getByRole('dialog', { name: 'Transportes El Sol' }).getByRole('tab', { name: 'Gestión', exact: true }).click()
  await expect(page.getByRole('region', { name: 'Gestión de Transportes El Sol' })).toBeVisible()
})

test('monitor reúne mapa territorial y predicción ilustrativa', async ({ page }) => {
  await page.goto('/clima')
  await expect(page.getByRole('heading', { name: 'Predicción territorial' })).toBeVisible()
  await expect(page.getByLabel('Escala de probabilidad prevista')).toContainText('100 %')
  const marco = page.locator('iframe[title="Mapa de predicción de riesgo por agencia"]')
  const caja = await marco.boundingBox()
  expect(caja!.height).toBeLessThanOrEqual(610)
  const frame = page.frameLocator('iframe[title="Mapa de predicción de riesgo por agencia"]')
  await expect(frame.locator('[data-agencias="5"]')).toHaveCount(1)
  await expect(frame.locator('[data-zonas="2"]')).toHaveCount(1)
  await expect(frame.locator('canvas.cauce-calor-tile').first()).toBeVisible()
  await elegir(page, 'Consultar agencia', 'Chepén')
  await expect(page.getByLabel('Predicción de Chepén')).toContainText('Chepén')
  await page.goto('/mapa')
  await expect(page).toHaveURL(/\/clima#mapa-calor$/)
  await expect(page.getByRole('heading', { name: 'Predicción territorial' })).toBeVisible()
})

test('el mapa se acerca con la rueda y recupera la vista de la zona', async ({ page }) => {
  await page.goto('/clima')
  const marco = page.locator('iframe[title="Mapa de predicción de riesgo por agencia"]')
  await expect(page.frameLocator('iframe[title="Mapa de predicción de riesgo por agencia"]').locator('[data-agencias="5"]')).toHaveCount(1)
  await marco.scrollIntoViewIfNeeded()
  const frame = page.frames().find((f) => f.url().includes('agencias.html'))
  expect(frame).toBeTruthy()
  const zoom = () =>
    frame!.evaluate(() => (window as unknown as { cauceMapa: { getZoom(): number } }).cauceMapa.getZoom())
  const inicial = await zoom()
  const caja = (await marco.boundingBox())!
  await page.mouse.move(caja.x + caja.width / 2, caja.y + caja.height / 2)
  await page.mouse.wheel(0, -500)
  await page.waitForTimeout(700)
  expect(await zoom()).toBeGreaterThan(inicial)
  await frame!.locator('.cauce-centrar a').click()
  await page.waitForTimeout(900)
  const centro = await frame!.evaluate(() => {
    const mapa = (window as unknown as { cauceMapa: { getCenter(): { lat: number; lng: number } } }).cauceMapa
    return mapa.getCenter()
  })
  expect(centro.lat).toBeGreaterThan(-7.9)
  expect(centro.lat).toBeLessThan(-7.3)
  expect(centro.lng).toBeGreaterThan(-79.5)
  expect(centro.lng).toBeLessThan(-79)
})

test('la predicción cambia con el peligro y el horizonte', async ({ page }) => {
  await page.goto('/clima')
  await expect(page.getByRole('heading', { name: 'Lluvias intensas en los próximos 30 días' })).toBeVisible()
  const detalle = page.getByLabel('Predicción de Virú')
  await expect(detalle).toContainText('30 días')
  const probabilidad = await detalle.locator('.text-display').innerText()
  await elegir(page, 'Horizonte', '7 días')
  await expect(page.getByRole('heading', { name: 'Lluvias intensas en los próximos 7 días' })).toBeVisible()
  await expect(detalle).toContainText('7 días')
  await expect(detalle.locator('.text-display')).not.toHaveText(probabilidad)
  await elegir(page, 'Peligro', 'Inundación y desborde')
  await expect(page.getByRole('heading', { name: 'Inundación y desborde en los próximos 7 días' })).toBeVisible()
  await expect(detalle).toContainText('Inundación y desborde')
})

test('al pasar el cursor por una agencia cambia el resumen', async ({ page }) => {
  await page.goto('/clima')
  const marco = page.locator('iframe[title="Mapa de predicción de riesgo por agencia"]')
  await marco.scrollIntoViewIfNeeded()
  const mapa = page.frameLocator('iframe[title="Mapa de predicción de riesgo por agencia"]')
  await expect(mapa.locator('[data-agencias="5"]')).toHaveCount(1)
  await mapa.locator('[title="Ver agencia Chepén"]').hover()
  const resumen = page.getByLabel('Predicción de Chepén')
  await expect(resumen).toBeVisible()
  await expect(resumen).toContainText('Chepén')
  await expect(page.getByRole('combobox', { name: 'Consultar agencia' })).toHaveText('Chepén')
  await mapa.locator('[title="Ver agencia Chiclayo Norte"]').hover()
  await expect(page.getByLabel('Predicción de Chiclayo Norte')).toBeVisible()
  await expect(page.getByRole('combobox', { name: 'Consultar agencia' })).toHaveText('Chiclayo Norte')
})

test('el asesor ve solo su agencia en el mapa de calor', async ({ page }) => {
  await page.goto('/clima')
  await page.getByRole('combobox', { name: 'Perfil', exact: true }).selectOption('asesor')
  await expect(page.getByRole('combobox', { name: 'Consultar agencia' })).toContainText('Trujillo Centro')
  const frame = page.frameLocator('iframe[title="Mapa de predicción de riesgo por agencia"]')
  await expect(frame.locator('[data-agencias="1"]')).toHaveCount(1)
})

test('un fallo de almacenamiento no confirma ni cambia una gestión', async ({ page }) => {
  await page.goto('/cartera?cliente=CL-004821&tab=gestion')
  await page.evaluate(() => {
    Storage.prototype.setItem = () => { throw new DOMException('Cuota de prueba agotada', 'QuotaExceededError') }
  })
  const detalle = page.getByRole('region', { name: 'Gestión de Bodega Santa Rosa' })
  await detalle.getByRole('textbox', { name: 'Observación', exact: true }).fill('Este registro no debe confirmarse.')
  await detalle.getByRole('button', { name: 'Guardar registro' }).click()
  await expect(detalle.getByRole('alert')).toContainText('No hay espacio para guardar.')
  await expect(detalle.getByRole('status')).toHaveCount(0)
  await expect(page.getByRole('dialog', { name: 'Bodega Santa Rosa' }).getByText('Pendiente', { exact: true })).toBeVisible()
  await expect(detalle.getByText('Contacto registrado', { exact: true })).toHaveCount(0)
})
