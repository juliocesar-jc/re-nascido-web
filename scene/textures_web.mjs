// Textures for the site: colour, and relief (r, g) with roughness (b) in one file. node scene/textures_web.mjs [name...]
import sharp from 'sharp'
const T = 'scene/textures', O = 'public/scene'
//             colour px, relief px
const SIZE = { tile: [1024, 1024], pale: [1024, 512], mahogany: [1024, 512], dado: [512, 512], concrete: [512, 512], plaster: [1024, 512], oak: [512, 512], sheet: [512, 512], crest: [1536, 1024], flag: [768, 256], banner: [768, 256], bluepaint: [1024, 512], asphalt: [1024, 1024] }
const only = process.argv.slice(2)
for (const [n, [k, s]] of Object.entries(SIZE)) {
  if (only.length && !only.includes(n)) continue
  await sharp(`${T}/${n}-color.png`).resize(k, k, { fit: 'fill' }).webp({ quality: 80 }).toFile(`${O}/${n}-color.webp`)
  const a = await sharp(`${T}/${n}-normal.png`).resize(s, s, { fit: 'fill' }).removeAlpha().raw().toBuffer(), r = await sharp(`${T}/${n}-rough.png`).resize(s, s, { fit: 'fill' }).toColourspace('b-w').raw().toBuffer()
  for (let i = 0; i < s * s; i++) a[i * 3 + 2] = r[i]
  await sharp(a, { raw: { width: s, height: s, channels: 3 } }).webp({ quality: 84, smartSubsample: true }).toFile(`${O}/${n}-nr.webp`)
}
if (!only.length) await sharp(`${T}/dirt.png`).resize(512).webp({ quality: 85 }).toFile(`${O}/dirt.webp`)
