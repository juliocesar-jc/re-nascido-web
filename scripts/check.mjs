// Goes through the site like a visitor and reports everything that is dead or broken.
//   node scripts/check.mjs [base url] [pt|en|es|all] [desktop|tablet|phone|small|side|all] [page...]
// For every page: status, errors of the console, requests that fail, content wider than the window, every link (status and #anchor),
// every button (it must change something on the page), images without text, repeated ids, and one <h1>.
import { chromium } from 'playwright'
import { readdirSync } from 'node:fs'
import { homedir } from 'node:os'

const [base = 'http://localhost:3471', langs = 'all', sizes = 'all', ...only] = process.argv.slice(2)
const PAGES = {
  pt: ['', 'funcoes', 'baixar', 'problemas', 'perguntas', 'novidades', 'seguranca', 'aviso-legal'],
  en: ['', 'features', 'download', 'troubleshooting', 'faq', 'whats-new', 'security', 'legal'],
  es: ['', 'funciones', 'descargar', 'problemas', 'preguntas', 'novedades', 'seguridad', 'aviso-legal'],
}
const cache = `${homedir()}/.cache/ms-playwright`, dir = readdirSync(cache).filter((d) => d.startsWith('chromium_headless_shell')).sort().at(-1)
const b = await chromium.launch({ executablePath: `${cache}/${dir}/chrome-headless-shell-linux64/chrome-headless-shell` })
const problems = [], outside = new Set(), known = new Map(); let links = 0, buttons = 0, pages = 0
const say = (where, what) => { problems.push(`${where}: ${what}`) }

/** Status and ids of an address of the site, asked once. */
async function look(ctx, href) {
  const u = new URL(href), k = u.origin + u.pathname + u.search
  if (!known.has(k)) known.set(k, (async () => { const r = await ctx.request.get(k); const t = (r.headers()['content-type'] ?? '').includes('html') ? await r.text() : ''; return { status: r.status(), ids: new Set([...t.matchAll(/\sid="([^"]+)"/g)].map((m) => m[1])) } })())
  return known.get(k)
}

async function visit(ctx, lang, path, size) {
  const url = `${base}/${lang}${path && `/${path}`}`, where = `${size} ${lang}/${path}`, pg = await ctx.newPage(); pages++
  pg.on('console', (m) => { if (m.type() === 'error') say(where, `console: ${m.text().slice(0, 220)}`) })
  pg.on('pageerror', (e) => say(where, `error: ${e.message.slice(0, 220)}`))
  pg.on('response', (r) => { if (r.status() >= 400) say(where, `${r.status()} ${r.url().slice(0, 160)}`) })
  // the light version by default; LAYOUT=1 tests the long layout of the 3D version, without drawing it (development server only)
  // there is no print dialog in here: printing leaves a mark, like any other button
  await pg.addInitScript(() => { window.print = () => document.documentElement.toggleAttribute('data-printed') })
  await pg.addInitScript((d) => { if (d) sessionStorage.setItem('layout-only', '1'); else sessionStorage.setItem('re-nascido', '{"quality":"light"}') }, !!process.env.LAYOUT)
  const r = await pg.goto(url, { waitUntil: 'load' }); if (r.status() !== 200) return say(where, `status ${r.status()}`)
  await pg.waitForTimeout(500)
  const f = await pg.evaluate(() => ({
    over: document.documentElement.scrollWidth - document.documentElement.clientWidth, h1: document.querySelectorAll('h1').length, title: document.title, text: document.querySelector('meta[name=description]')?.content ?? '',
    ids: [...document.querySelectorAll('[id]')].map((e) => e.id).filter((x, i, a) => a.indexOf(x) !== i), alt: [...document.images].filter((i) => !i.hasAttribute('alt')).map((i) => i.src),
    links: [...document.querySelectorAll('a')].map((a) => ({ href: a.href, name: (a.textContent.trim() || a.getAttribute('aria-label') || a.querySelector('img')?.alt || '').slice(0, 60) })),
    bare: [...document.querySelectorAll('button')].filter((x) => !(x.textContent.trim() || x.getAttribute('aria-label') || x.title)).length,
    keys: (document.body.innerText.match(/\b[a-z-]+(\.[a-zA-Z0-9]+){2,}\b/g) ?? []).filter((x) => /^(page-|title\.|nav\.|panel\.|faq\.)/.test(x)),
  }))
  if (f.over > 0) say(where, `content ${f.over}px wider than the window`)
  if (f.h1 !== 1) say(where, `${f.h1} h1`); if (!f.title || !f.text) say(where, 'no title or description')
  for (const x of f.ids) say(where, `repeated id ${x}`); for (const x of f.alt) say(where, `image without alt ${x}`); if (f.bare) say(where, `${f.bare} buttons without a name`); for (const x of f.keys) say(where, `text missing: ${x}`)
  const own = new Set(await pg.evaluate(() => [...document.querySelectorAll('[id]')].map((e) => e.id)))
  await Promise.all(f.links.map(async ({ href, name }) => {
    links++; if (!href) return say(where, `link without address "${name}"`); if (!name) say(where, `link without a name ${href}`)
    if (!href.startsWith(base)) { outside.add(href); return }
    const u = new URL(href), here = u.pathname === new URL(url).pathname, t = await look(ctx, href), id = decodeURIComponent(u.hash.slice(1))
    if (t.status !== 200) say(where, `link "${name}" gives ${t.status}: ${href}`); else if (id && !(here ? own : t.ids).has(id)) say(where, `link "${name}" points to nothing: ${href}`)
  }))
  // every button that a visitor can see has to do something
  const n = await pg.locator('main button, footer button, header button').count()
  for (let i = 0; i < n; i++) {
    const el = pg.locator('main button, footer button, header button').nth(i)
    if (!(await el.isVisible().catch(() => false)) || await el.isDisabled().catch(() => true) || await el.getAttribute('aria-disabled') === 'true') continue
    await el.scrollIntoViewIfNeeded({ timeout: 1500 }).catch(() => {}); if (await el.evaluate((e) => !!e.closest('[inert]')).catch(() => true)) continue
    // in the 3D layout the texts take turns: the focus of the keyboard walks to the turn of the button, and then it must take a click
    if (process.env.LAYOUT && await el.evaluate((e) => !!e.closest('section[data-stage]'))) { await el.focus(); await pg.waitForTimeout(1100) }
    const name = ((await el.innerText().catch(() => '')) || (await el.getAttribute('aria-label').catch(() => '')) || '').replace(/\s+/g, ' ').slice(0, 50); buttons++
    await pg.evaluate(() => { window.__n = 0; window.__o?.disconnect(); window.__o = new MutationObserver((l) => { window.__n += l.length }); window.__o.observe(document.documentElement, { subtree: true, childList: true, attributes: true, characterData: true }); window.__p = [scrollY, ...[...document.querySelectorAll('*')].filter((e) => e.scrollWidth > e.clientWidth + 4).map((e) => e.scrollLeft)].join() })
    const pressed = await el.evaluate((e) => [e.getAttribute('aria-pressed'), e.getAttribute('aria-selected'), e.getAttribute('aria-current'), e.getAttribute('aria-checked'), e.getAttribute('aria-expanded')].some((v) => v === 'true'))
    // a big button may be under a text at its centre: a visitor presses the part that can be seen
    const at = await el.evaluate((e) => { const b = e.getBoundingClientRect(); for (const y of [.5, .2, .8, .05, .95]) for (const x of [.5, .15, .85, .03, .97]) { const X = b.left + b.width * x, Y = b.top + b.height * y, t = document.elementFromPoint(X, Y); if (t && (t === e || e.contains(t))) return { x: b.width * x, y: b.height * y } } return null }).catch(() => null)
    try { await el.click({ timeout: 2500, ...(at && { position: at }) }) } catch (e) { say(where, `button "${name}" cannot be pressed: ${e.message.split('\n').find((l) => l.includes('intercepts')) ?? e.message.split('\n')[0]}`.slice(0, 260)); continue }
    await pg.waitForTimeout(140)
    const did = await pg.evaluate(() => window.__n > 0 || !!document.querySelector('dialog[open]') || window.__p !== [scrollY, ...[...document.querySelectorAll('*')].filter((e) => e.scrollWidth > e.clientWidth + 4).map((e) => e.scrollLeft)].join()).catch(() => true)
    if (!did && !pressed) say(where, `button "${name}" does nothing`)
    if (await pg.locator('dialog[open]').count()) await pg.keyboard.press('Escape')
    if (!pg.url().startsWith(url)) await pg.goto(url, { waitUntil: 'load' })
  }
  await pg.close()
}

const SIZES = { desktop: { viewport: { width: 1440, height: 900 } }, tablet: { viewport: { width: 768, height: 1024 }, hasTouch: true }, phone: { viewport: { width: 390, height: 844 }, hasTouch: true, isMobile: true }, small: { viewport: { width: 360, height: 640 }, hasTouch: true, isMobile: true }, side: { viewport: { width: 844, height: 390 }, hasTouch: true, isMobile: true } }
const L = langs === 'all' ? Object.keys(PAGES) : [langs], S = sizes === 'all' ? Object.keys(SIZES) : [sizes], jobs = []
for (const size of S) {
  const ctx = await b.newContext(SIZES[size])
  for (const lang of L) PAGES[lang].forEach((p, i) => { if (!only.length || only.includes(PAGES.en[i] || 'home')) jobs.push(() => visit(ctx, lang, p, size).catch((e) => say(`${size} ${lang}/${p}`, e.message.slice(0, 200)))) })
}
await Promise.all(Array.from({ length: +(process.env.TABS ?? 3) }, async () => { while (jobs.length) await jobs.shift()() }))
await b.close()
console.log(`${pages} pages, ${links} links, ${buttons} buttons, ${outside.size} addresses outside the site`)
if (process.env.OUTSIDE) console.log([...outside].sort().join('\n'))
console.log(problems.length ? [...new Set(problems)].join('\n') : 'nothing broken'); process.exitCode = problems.length ? 1 : 0
