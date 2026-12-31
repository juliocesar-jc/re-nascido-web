import { test } from '@playwright/test'
import { expect, open, PAGES } from './site'

test('features: nothing jumps while the page goes by', async ({ page, browserName }) => {
  test.skip(browserName !== 'chromium', 'only Chromium measures it')
  test.setTimeout(120_000)
  await page.addInitScript(() => {
    const w = window as unknown as { __shift: number; __who: string[] }; w.__shift = 0; w.__who = []
    new PerformanceObserver((l) => { for (const e of l.getEntries() as (PerformanceEntry & { value: number; sources: { node?: Element; previousRect: DOMRect; currentRect: DOMRect }[] })[]) { w.__shift += e.value; for (const s of e.sources) w.__who.push(`${e.value.toFixed(3)} ${s.node?.nodeName}.${(s.node as HTMLElement)?.className} ${JSON.stringify(s.previousRect)} > ${JSON.stringify(s.currentRect)}`) } }).observe({ type: 'layout-shift', buffered: true })
  })
  await open(page, PAGES.features[0])
  for (;;) {
    const end = await page.evaluate(() => { scrollBy({ top: innerHeight * .45, behavior: 'instant' }); return scrollY + innerHeight >= document.documentElement.scrollHeight - 2 })
    await page.waitForTimeout(130); if (end) break
  }
  const { shift, who } = await page.evaluate(() => { const w = window as unknown as { __shift: number; __who: string[] }; return { shift: w.__shift, who: w.__who.slice(0, 12) } })
  expect(shift, who.join('\n')).toBeLessThan(.05)
})
