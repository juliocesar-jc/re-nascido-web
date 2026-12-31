import { test } from '@playwright/test'
import { expect, open, PAGES, still } from './site'

// a small notebook, a full HD screen at 150%, and a full HD screen
for (const [width, height] of [[1366, 768], [1280, 720], [1280, 633], [1920, 1080]]) for (const path of PAGES.security) {
  test(`${path} ${width}x${height}: the plan and what it says fit in one window, from 1 to 8`, async ({ page, isMobile }) => {
    test.skip(isMobile, 'on a phone the explanation stays at the bottom of the window')
    await page.setViewportSize({ width, height }); await open(page, path)
    const board = page.locator('[class*=board]').filter({ has: page.locator('input[name=path]') })
    await board.evaluate((e) => scrollBy({ top: e.getBoundingClientRect().top - 60, behavior: 'instant' })); await still(page)
    for (const x of await page.locator('input[name=situation]').all()) {
      await x.check({ force: true })
      for (const p of await page.locator('input[name=path]').all()) {
        await p.check({ force: true })
        const b = await board.evaluate((e) => { const r = e.getBoundingClientRect(); return { top: r.top, bottom: r.bottom, words: Math.max(...[...e.querySelectorAll('p, h3')].map((q) => q.getBoundingClientRect().bottom)) } })
        expect(b.top, 'top').toBeGreaterThanOrEqual(52)
        expect(b.bottom, 'bottom').toBeLessThanOrEqual(height)
        expect(b.words, 'the texts end inside it').toBeLessThanOrEqual(b.bottom + 1)
      }
    }
  })
}
