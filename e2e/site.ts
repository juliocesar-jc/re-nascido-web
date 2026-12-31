import { expect, type Page } from '@playwright/test'

/** The same page in the three languages. */
export const PAGES = {
  home: ['pt', 'en', 'es'],
  features: ['pt/funcoes', 'en/features', 'es/funciones'],
  download: ['pt/baixar', 'en/download', 'es/descargar'],
  troubleshooting: ['pt/problemas', 'en/troubleshooting', 'es/problemas'],
  faq: ['pt/perguntas', 'en/faq', 'es/preguntas'],
  news: ['pt/novidades', 'en/whats-new', 'es/novedades'],
  security: ['pt/seguranca', 'en/security', 'es/seguridad'],
  legal: ['pt/aviso-legal', 'en/legal', 'es/aviso-legal'],
} as const

/** The home page has two heights. `scene` lays out the long one without drawing the 3D (development server only). */
export async function version(page: Page, kind: 'light' | 'scene') {
  await page.addInitScript((k) => {
    if (k === 'light') sessionStorage.setItem('re-nascido', JSON.stringify({ quality: 'light', ...JSON.parse(sessionStorage.getItem('re-nascido') ?? '{}') }))
    else sessionStorage.setItem('layout-only', '1')
  }, kind)
}

/** Opens a page and waits until it answers to clicks and stands still. */
export async function open(page: Page, path: string) {
  await page.goto(`/${path}`, { waitUntil: 'load' })
  await page.evaluate(() => document.fonts.ready)
  await page.waitForFunction(() => document.documentElement.dataset.motion !== undefined)
  await still(page)
}

/** The scroll and the height of the page stopped changing. */
export async function still(page: Page) {
  await page.evaluate(async () => {
    let last = '', same = 0
    for (let i = 0; i < 300 && same < 20; i++) { await new Promise(requestAnimationFrame); const now = `${scrollY.toFixed(1)} ${document.documentElement.scrollHeight}`; same = now === last ? same + 1 : 0; last = now }
  })
}

/** Watches one element for a while and tells how far it went from where it was, in pixels. */
export async function drift(page: Page, selector: string, act: () => Promise<unknown>, ms = 900) {
  await page.evaluate((s) => {
    const e = document.querySelector(s)!, from = e.getBoundingClientRect().top, w = window as unknown as { __far: number; __on: number }, me = Math.random()
    // the watch before this one may not have seen its end yet
    w.__far = 0; w.__on = me
    const f = () => { if (w.__on !== me) return; w.__far = Math.max(w.__far, Math.abs(e.getBoundingClientRect().top - from)); requestAnimationFrame(f) }
    requestAnimationFrame(f)
  }, selector)
  await act(); await page.waitForTimeout(ms)
  return page.evaluate(() => { const w = window as unknown as { __far: number; __on: number }; w.__on = 0; return w.__far })
}

export const top = (page: Page) => page.evaluate(() => Math.round(scrollY))
export { expect }
