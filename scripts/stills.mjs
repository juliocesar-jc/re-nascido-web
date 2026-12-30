// Still pictures of the 3D, for the light version and for the top of the inner pages. Drawn by the processor, so any machine can do it.
//   npm run dev, and then   node scripts/stills.mjs <out dir> <w> <h> <quality|draft> [names...]
// Every shot is a moment of the story (track of /<lang> and point of its scroll, which decide the light) and, if it has one, its own camera.
import { chromium } from 'playwright'
import { mkdirSync, readdirSync, statSync } from 'node:fs'
import { homedir } from 'node:os'
import sharp from 'sharp'
import { SHOTS } from './shots.mjs'

const [out = '/tmp/stills', w = 1920, h = 1080, mode = 'draft', ...only] = process.argv.slice(2), tall = +w < +h; mkdirSync(out, { recursive: true })
const cache = `${homedir()}/.cache/ms-playwright`, dir = readdirSync(cache).filter((d) => d.startsWith('chromium_headless_shell')).sort().at(-1)
const b = await chromium.launch({ executablePath: `${cache}/${dir}/chrome-headless-shell-linux64/chrome-headless-shell`, args: ['--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'] })
const pg = await b.newPage({ viewport: { width: +w, height: +h } }); pg.on('pageerror', (e) => console.log('error', e.message.slice(0, 300)))
// on automatic, a drawing this slow would fall back to the light version
await pg.addInitScript(() => sessionStorage.setItem('re-nascido', '{"quality":"full"}'))
await pg.goto(process.env.URL ?? 'http://localhost:3471/en', { waitUntil: 'load' })
const got = await pg.waitForFunction(() => { const d = window.__director; if (d) d.run(false); return d ? '3d' : document.querySelector('canvas[data-mode=light]') && 'light' }, null, { timeout: 25000 }).then((r) => r.jsonValue())
if (got !== '3d') { console.log('this window gets the light version: make it at least 600 pixels tall'); await b.close(); process.exit(1) }
for (const x of SHOTS) {
  if (only.length && !only.includes(x.name)) continue
  const t = Date.now(), pose = tall ? x.tall ?? x.pose : x.pose
  // read from the canvas in the same breath as the last frame, so nothing of the page can be in the picture
  const url = await pg.evaluate(async ({ track, p, pose, data }) => {
    const d = window.__director, el = document.querySelectorAll('section[data-stage]')[track]; d.view.pose = undefined
    scrollTo({ top: el.getBoundingClientRect().top + scrollY + p * (el.offsetHeight - innerHeight), behavior: 'instant' })
    d.frame(0); for (let k = 0; k < 200 && !d.stages.get(el.dataset.stage)?.stage; k++) await new Promise((r) => setTimeout(r, 150))
    d.view.pose = pose; for (let k = 0; k < 5; k++) { Object.assign(window.__data, data); d.frame(1.3) }
    return document.querySelector('canvas[data-mode]').toDataURL('image/png')
  }, { track: x.track, p: x.p, pose, data: x.data ?? {} })
  const png = Buffer.from(url.slice(url.indexOf(',') + 1), 'base64'), f = `${out}/still-${x.name}${tall ? '-tall' : ''}.${mode === 'quality' ? 'webp' : 'jpg'}`
  await (mode === 'quality' ? sharp(png).removeAlpha().resize(+w).webp({ quality: 74 }) : sharp(png).removeAlpha().resize(+w).jpeg({ quality: 82 })).toFile(f); console.log(f, Math.round(statSync(f).size / 1024), 'kB', Date.now() - t, 'ms')
}
await b.close()
