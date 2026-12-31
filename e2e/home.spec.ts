import { test, type Page } from '@playwright/test'
import { expect, open, PAGES, still, version } from './site'

const picture = (page: Page, s: string) => page.locator(s).first().evaluate((c) => (c as HTMLCanvasElement).toDataURL())

test.describe('home', () => {
  test('the heart monitor runs by itself', async ({ page, isMobile }) => {
    test.skip(isMobile, 'a phone has no monitor')
    await version(page, 'light'); await open(page, PAGES.home[0])
    const a = await picture(page, 'main canvas'); await page.waitForTimeout(350)
    expect(await picture(page, 'main canvas')).not.toBe(a)
  })

  test('the heart monitor is flat after the place of the visitor', async ({ page, isMobile }) => {
    test.skip(isMobile, 'a phone has no monitor')
    await version(page, 'light'); await open(page, PAGES.features[0])
    /** Height in pixels of what is drawn in bright white, in a slice of the width. */
    const tall = (from: number, to: number) => page.locator('header canvas').first().evaluate((e, [a, b]) => {
      const c = e as HTMLCanvasElement, w = c.width, d = c.getContext('2d')!.getImageData(0, 0, w, c.height).data
      let lo = c.height, hi = 0
      for (let y = 0; y < c.height; y++) for (let x = Math.floor(w * a); x < w * b; x++) if (d[(y * w + x) * 4 + 3] > 150) { lo = Math.min(lo, y); hi = Math.max(hi, y) }
      return Math.max(0, hi - lo)
    }, [from, to] as const)
    const max = async (a: number, b: number) => { let m = 0; for (let i = 0; i < 25; i++) { m = Math.max(m, await tall(a, b)); await page.waitForTimeout(90) } return m }
    await page.evaluate(() => scrollTo({ top: (document.documentElement.scrollHeight - innerHeight) * .5, behavior: 'instant' })); await still(page)
    expect(await max(.15, .45)).toBeGreaterThan(14)
    expect(await max(.62, .86)).toBeLessThan(9)
  })

  test('with less movement the heart monitor is still', async ({ page, isMobile }) => {
    test.skip(isMobile, 'a phone has no monitor')
    await page.emulateMedia({ reducedMotion: 'reduce' }); await open(page, PAGES.home[0])
    const a = await picture(page, 'main canvas'); await page.waitForTimeout(500)
    expect(await picture(page, 'main canvas')).toBe(a)
  })

  test('the clips go on under the mouse, and stop with the button', async ({ page, isMobile }) => {
    test.skip(isMobile, 'no mouse on a phone')
    await version(page, 'light'); await open(page, PAGES.home[1])
    const strip = page.locator('[aria-roledescription=carousel]'), fill = () => strip.locator('[data-mark][data-on] i').evaluate((e) => new DOMMatrix(getComputedStyle(e).transform).a)
    await strip.locator('ul').evaluate((e) => scrollBy({ top: e.getBoundingClientRect().top - 120, behavior: 'instant' })); await still(page)
    await strip.locator('ul').hover(); await page.waitForTimeout(400)
    const a = await fill(); await page.waitForTimeout(900)
    expect(await fill()).toBeGreaterThan(a + .05)
    await strip.locator('[data-playing]').click()
    const b = await fill(); await page.waitForTimeout(600)
    expect(await fill()).toBeCloseTo(b, 2)
  })

  test('the day the servers closed is complete', async ({ page }) => {
    await version(page, 'light')
    for (const [path, date] of [['pt', '29/06/2025'], ['en', 'June 29, 2025'], ['es', '29/06/2025']]) {
      await open(page, path); await expect(page.locator('[class*=since]')).toContainText(date)
    }
  })
})

test.describe('the launcher up close', () => {
  const arrive = async (page: Page) => {
    await version(page, 'scene'); await open(page, PAGES.home[0])
    await page.evaluate(() => { const e = document.getElementById('explore')!; scrollTo({ top: e.getBoundingClientRect().top + scrollY + .75 * (e.offsetHeight - innerHeight), behavior: 'instant' }) })
    return page.locator('#explore h3 button')
  }
  test('the first part is open and the next one asks for a click', async ({ page }) => {
    const rows = await arrive(page)
    await expect(rows.first()).toHaveAttribute('aria-expanded', 'true')
    await expect(page.locator('#explore [data-next]')).toHaveCount(1)
  })
  test('it goes on by itself until somebody touches it', async ({ page }) => {
    const rows = await arrive(page)
    await expect(rows.nth(1)).toHaveAttribute('aria-expanded', 'true', { timeout: 12_000 })
    await rows.nth(3).click(); await page.waitForTimeout(8500)
    await expect(rows.nth(3)).toHaveAttribute('aria-expanded', 'true')
    await expect(page.locator('#explore [data-next]')).toHaveCount(0)
  })
  test('with less movement nothing opens by itself', async ({ page }) => {
    await page.addInitScript(() => sessionStorage.setItem('re-nascido', '{"motion":false}'))
    const rows = await arrive(page)
    await expect(rows.first()).toHaveAttribute('aria-expanded', 'true'); await page.waitForTimeout(8500)
    await expect(rows.first()).toHaveAttribute('aria-expanded', 'true')
  })
})
