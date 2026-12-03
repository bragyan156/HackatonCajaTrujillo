// SVG locales para la demo. Fuente: DiceBear / Lorelei, Lisa Wischofsky (CC0 1.0).
// No se solicita ningún avatar externo al navegar por la aplicación.
import { mkdir, writeFile } from 'node:fs/promises'

const carpeta = new URL('../src/assets/avatares/', import.meta.url)
const avatares = [
  { archivo: 'diego.svg', seed: 'Diego', fondo: 'd8e8e1' },
  { archivo: 'marisol.svg', seed: 'Marisol', fondo: 'e7ddf2' },
  { archivo: 'carlos.svg', seed: 'Carlos', fondo: 'f4e1c5' },
  { archivo: 'elena.svg', seed: 'Elena', fondo: 'f1d8d2' },
]

await mkdir(carpeta, { recursive: true })
await Promise.all(avatares.map(async ({ archivo, seed, fondo }) => {
  const url = `https://api.dicebear.com/11.x/lorelei/svg?seed=${seed}&backgroundColor=${fondo}`
  const respuesta = await fetch(url)
  if (!respuesta.ok) throw new Error(`Avatar ${archivo}: HTTP ${respuesta.status}`)
  const svg = await respuesta.text()
  // Conservar la atribución original. Rechazar scripts o contenido activo.
  if (!svg.startsWith('<svg ') || /<script|<foreignObject|\son[a-z]+\s*=/i.test(svg)) {
    throw new Error(`El archivo ${archivo} no es un SVG de imagen válido.`)
  }
  await writeFile(new URL(archivo, carpeta), svg, { encoding: 'utf8', flag: 'wx' })
  console.log(`Avatar guardado: ${archivo}`)
}))
