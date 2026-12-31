import { test } from '@playwright/test'
import { expect, open, PAGES, still, top, version } from './site'

test.describe('F8 panel', () => {
  test('opening and closing it never moves the page', async ({ page, isMobile }) => {
    test.skip(isMobile, 'no F8 on a phone')
    test.setTimeout(120_000)
    await version(page, 'scene'); await open(page, PAGES.home[0])
    // the visitor used the bots before going on: the keyboard focus is still there
    await page.evaluate(() => { const e = document.querySelector<HTMLElement>('section[data-stage]')!; scrollTo({ top: e.offsetTop + .55 * (e.offsetHeight - innerHeight), behavior: 'instant' }) }); await still(page)
    await page.getByRole('group', { name: 'Bots' }).getByRole('button').last().click()
    const places = await page.evaluate(() => [...document.querySelectorAll('section')].map((e) => Math.round(e.getBoundingClientRect().top + scrollY + Math.min(200, e.offsetHeight / 3))))
    for (const y of [...new Set(places)]) {
      await page.evaluate((v) => scrollTo({ top: v, behavior: 'instant' }), y); await still(page)
      const before = await top(page)
      for (let i = 0; i < 3; i++) {
        await page.keyboard.press('F8'); await expect(page.locator('dialog[open]')).toBeVisible(); await page.waitForTimeout(80)
        expect(await top(page), `open at ${y}`).toBe(before)
        await page.keyboard.press('F8'); await expect(page.locator('dialog[open]')).toHaveCount(0); await page.waitForTimeout(80)
        expect(await top(page), `closed at ${y}`).toBe(before)
      }
    }
  })

  test('the wheel keeps its place too', async ({ page, isMobile }) => {
    test.skip(isMobile, 'no wheel on a phone')
    await version(page, 'light'); await open(page, PAGES.home[0])
    await page.mouse.move(600, 400); for (let i = 0; i < 12; i++) await page.mouse.wheel(0, 300)
    await still(page); await page.mouse.wheel(0, 400)
    await page.waitForTimeout(60); await page.keyboard.press('F8'); await page.waitForTimeout(700)
    const before = await top(page)
    await page.mouse.wheel(0, 500); await page.waitForTimeout(400)
    await page.keyboard.press('Escape'); await page.waitForTimeout(500)
    expect(Math.abs(await top(page) - before)).toBeLessThan(3)
  })

  test('there is no sound left', async ({ page }) => {
    await open(page, PAGES.features[1])
    await page.evaluate(() => dispatchEvent(new Event('panel')))
    await expect(page.locator('dialog[open]')).toBeVisible()
    await expect(page.locator('dialog[open]')).not.toContainText(/sound|ambien/i)
  })
})
