/**
 * Genera los recursos de marca desde el logo entregado.
 *
 * El logo original ya tiene fondo transparente. Este script recorta la marca,
 * extrae la C para los espacios cuadrados y produce los iconos de la PWA. Ejecutar con
 * `npm run marca` solo cuando cambie scripts/assets/logo-origen.png.
 */
import { mkdir, readFile } from 'node:fs/promises'
import path from 'node:path'
import sharp from 'sharp'

const raiz = path.resolve(import.meta.dirname, '..')
const origen = path.join(raiz, 'scripts/assets/logo-origen.png')
const marca = path.join(raiz, 'src/assets/marca')
const iconos = path.join(raiz, 'public/icons')
const publico = path.join(raiz, 'public')

const REGIONES = {
  completo: { left: 397, top: 145, width: 1410, height: 440 },
  simbolo: { left: 405, top: 155, width: 370, height: 380 },
}

async function recortar(region) {
  const recorte = await sharp(origen).extract(region).toBuffer()
  return sharp(recorte)
    .trim({ threshold: 1 })
    .png({ compressionLevel: 9, palette: true, colours: 128 })
    .toBuffer()
}

async function conFondo(simbolo, lado, altoSimbolo, salida) {
  const recorte = await sharp(simbolo).resize({ height: altoSimbolo }).toBuffer()
  const { width, height } = await sharp(recorte).metadata()
  await sharp({
    create: {
      width: lado,
      height: lado,
      channels: 4,
      background: '#161616',
    },
  })
    .composite([{ input: recorte, left: Math.round((lado - width) / 2), top: Math.round((lado - height) / 2) }])
    .png({ compressionLevel: 9, palette: true, colours: 64 })
    .toFile(salida)
}

await mkdir(marca, { recursive: true })
await mkdir(iconos, { recursive: true })

const completo = await recortar(REGIONES.completo)
const simbolo = await recortar(REGIONES.simbolo)

await sharp(completo).toFile(path.join(marca, 'cauce-logo.png'))
await sharp(simbolo).toFile(path.join(marca, 'cauce-simbolo.png'))

await conFondo(simbolo, 192, 136, path.join(iconos, 'icon-192.png'))
await conFondo(simbolo, 512, 360, path.join(iconos, 'icon-512.png'))
await conFondo(simbolo, 512, 300, path.join(iconos, 'icon-maskable-512.png'))
await conFondo(simbolo, 180, 132, path.join(publico, 'apple-touch-icon.png'))

const favicon = await sharp(simbolo).resize({ height: 60 }).toBuffer()
await sharp({ create: { width: 64, height: 64, channels: 4, background: { r: 0, g: 0, b: 0, alpha: 0 } } })
  .composite([{ input: favicon, gravity: 'center' }])
  .png()
  .toFile(path.join(publico, 'favicon.png'))

const generado = await readFile(path.join(marca, 'cauce-simbolo.png'))
console.log(`Marca generada. Símbolo: ${generado.length} bytes.`)
