import { test } from '@playwright/test'
import { drift, expect, open, PAGES, still, version } from './site'

test.describe('questions', () => {
  test('the question stays under the pointer while answers open and close', async ({ page }) => {
    test.setTimeout(120_000)
    await open(page, PAGES.faq[0])
    const ids = await page.$$eval('details[name=question]', (l) => l.slice(0, 6).map((e) => e.id))
    // downwards: each one closes the one above it
    for (const id of ids) {
      const it = page.locator(`#${id} > summary`)
      await it.evaluate((e) => scrollBy({ top: e.getBoundingClientRect().top - innerHeight * .4, behavior: 'instant' })); await still(page)
      expect(await drift(page, `#${id} > summary`, () => it.click()), `opening ${id}`).toBeLessThan(3)
      await expect(page.locator(`#${id}`)).toHaveAttribute('open', '')
    }
    const last = ids.at(-1)!
    expect(await drift(page, `#${last} > summary`, () => page.locator(`#${last} > summary`).click()), 'closing').toBeLessThan(3)
  })

  test('an answer takes its time to close', async ({ page, browserName }) => {
    test.skip(browserName !== 'chromium', 'the others open and close at once')
    await open(page, PAGES.faq[0])
    const it = page.locator('details[name=question]').first(), height = () => it.evaluate((e) => e.getBoundingClientRect().height)
    await it.locator('summary').click(); await page.waitForTimeout(800)
    const full = await height()
    const seen = await it.evaluate(async (e) => { (e.querySelector('summary') as HTMLElement).click(); const l: number[] = []; for (let i = 0; i < 40; i++) { await new Promise(requestAnimationFrame); l.push(e.getBoundingClientRect().height) } return l })
    // a busy machine draws few pictures, but never none between open and closed
    expect(seen.filter((h) => h < full - 4 && h > seen.at(-1)! + 4).length).toBeGreaterThan(1)
  })

  test('before you download: the first question is open', async ({ page }) => {
    await version(page, 'light')
    for (const path of PAGES.home) {
      await open(page, path)
      const list = page.locator('details[name=faq]')
      await expect(list.first()).toHaveAttribute('open', '')
      await expect(page.locator('details[name=faq][open]')).toHaveCount(1)
    }
  })

  test('before you download: opening one does not move it', async ({ page }) => {
    await version(page, 'light'); await open(page, PAGES.home[0])
    const it = page.locator('details[name=faq]').nth(2)
    await it.evaluate((e) => { e.dataset.test = 'x'; scrollBy({ top: e.getBoundingClientRect().top - innerHeight * .5, behavior: 'instant' }) }); await still(page)
    expect(await drift(page, '[data-test=x] > summary', () => it.locator('summary').click())).toBeLessThan(3)
  })
})
