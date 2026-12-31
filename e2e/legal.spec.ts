import { test } from '@playwright/test'
import { expect, open, PAGES } from './site'

// the same variable that the site reads: with it there is a private way to write, without it nothing is promised
const contact = process.env.CONTACT_EMAIL
test('legal: the private contact shows up only when there is one', async ({ page }) => {
  for (const path of PAGES.legal) {
    await open(page, path)
    await expect(page.locator('main a[href^="mailto:"]')).toHaveCount(contact ? 2 : 0)
    if (contact) await expect(page.locator('main a[href^="mailto:"]').first()).toHaveText(contact)
    await expect(page.locator('main')).toContainText('2026')
  }
})
