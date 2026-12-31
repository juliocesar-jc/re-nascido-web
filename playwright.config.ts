import { defineConfig, devices } from '@playwright/test'

/*
 * npm run e2e. By default it opens the development server of the site (port 3471). BASE_URL points it at another copy, for
 * example a production build. Few workers on purpose: the browsers share the machine with other work.
 */
const baseURL = process.env.BASE_URL ?? 'http://localhost:3471'

export default defineConfig({
  testDir: 'e2e',
  fullyParallel: true,
  workers: +(process.env.WORKERS ?? 2),
  retries: process.env.CI ? 1 : 0,
  timeout: 60_000,
  reporter: [['list']],
  use: { baseURL, trace: 'retain-on-failure' },
  projects: [
    // with a real scroll bar, as in the browser of the visitor: opening a window over the page must not change its width
    { name: 'chromium', use: { ...devices['Desktop Chrome'], viewport: { width: 1440, height: 900 }, launchOptions: { ignoreDefaultArgs: ['--hide-scrollbars'] } } },
    { name: 'firefox', use: { ...devices['Desktop Firefox'], viewport: { width: 1440, height: 900 } } },
    { name: 'webkit', use: { ...devices['Desktop Safari'], viewport: { width: 1440, height: 900 } } },
    { name: 'phone', use: { ...devices['Pixel 7'] } },
  ],
  webServer: process.env.BASE_URL ? undefined : { command: 'npm run dev', url: `${baseURL}/pt`, reuseExistingServer: true, timeout: 120_000 },
})
