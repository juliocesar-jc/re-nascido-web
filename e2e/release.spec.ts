import { createServer, type Server } from 'node:http'
import { spawn, type ChildProcess } from 'node:child_process'
import { test } from '@playwright/test'
import { REPO, VERSION } from '../src/project'
import { newer, readRelease } from '../src/release'
import { expect, PAGES } from './site'

const A = 'a'.repeat(64), B = 'b'.repeat(64)
/** A release as the API of GitHub answers it. */
const item = (number: string, more: object = {}, digest: string | null = `sha256:${A}`) => ({
  tag_name: `v${number}`, draft: false, prerelease: false, published_at: '2027-02-03T10:00:00Z',
  assets: [
    { name: 'RE-NASCIDO.exe', size: 12_340_000, digest, browser_download_url: `${REPO}/releases/download/v${number}/RE-NASCIDO.exe` },
    { name: 'SHA256SUMS.txt', size: 90, browser_download_url: `${REPO}/releases/download/v${number}/SHA256SUMS.txt` },
  ], ...more,
})
const none = async () => { throw new Error('must not be asked') }

test.describe('one release of the feed', () => {
  test.skip(({ browserName, isMobile }) => browserName !== 'chromium' || isMobile, 'nothing of this happens in a browser')
  test('is read whole', async () => {
    expect(await readRelease(item('1.4.0'), none)).toEqual({ number: '1.4.0', megabytes: 12.3, sha256: A, date: '2027-02-03', page: `${REPO}/releases/tag/v1.4.0`, file: `${REPO}/releases/download/v1.4.0/RE-NASCIDO.exe` })
  })
  test('without a sum from GitHub uses the list of the project', async () => {
    expect((await readRelease(item('1.4.0', {}, null), async () => `${A}  other.exe\n${B} *RE-NASCIDO.exe\r\n`))?.sha256).toBe(B)
    expect(await readRelease(item('1.4.0', {}, null), async () => `${A}  other.exe`)).toBeNull()
    expect(await readRelease(item('1.4.0', {}, null), none)).toBeNull()
  })
  test('is left out when it is not ready or not ours', async () => {
    for (const x of [item('1.4.0', { draft: true }), item('1.4.0', { prerelease: true }), item('1.4.0', { assets: [] }), item('1.4.0', { tag_name: 'v1.4.0-rc1' }), item('1.4.0', { published_at: null }),
      item('1.4.0', { assets: [{ name: 'RE-NASCIDO.exe', size: 1, digest: `sha256:${A}`, browser_download_url: 'https://example.com/RE-NASCIDO.exe' }] }), {}]) expect(await readRelease(x, none)).toBeNull()
  })
  test('counts numbers, not letters', () => { expect(newer('1.10.0', '1.9.9')).toBe(true); expect(newer('1.0.2', '1.0.2')).toBe(false); expect(newer('1.0.1', '1.0.2')).toBe(false) })
})

/*
 * The whole way, on a production build made with the same RELEASES_URL and a short RELEASES_SECONDS:
 *   BUILD=/path/of/the/build RELEASES_URL=http://127.0.0.1:3499/feed RELEASES_SECONDS=2 npx playwright test release
 */
test.describe('a new version of the launcher', () => {
  const build = process.env.BUILD, site = 'http://127.0.0.1:3476'
  test.skip(({ browserName, isMobile }) => !build || browserName !== 'chromium' || isMobile, 'needs a production build')
  test.describe.configure({ mode: 'serial' })
  let feed: Server, app: ChildProcess, answer: () => [number, unknown] = () => [200, [item(VERSION.number)]]
  test.beforeAll(async () => {
    feed = createServer((_, r) => { const [code, body] = answer(); r.writeHead(code, { 'content-type': 'application/json' }); r.end(JSON.stringify(body)) }).listen(3499, '127.0.0.1')
    app = spawn(process.execPath, ['node_modules/next/dist/bin/next', 'start', '-p', '3476'], { cwd: build, stdio: 'ignore', env: process.env })
    await expect.poll(() => fetch(`${site}/en`).then((r) => r.status, () => 0), { timeout: 30_000 }).toBe(200)
  })
  test.afterAll(() => { app?.kill(); feed?.close() })
  /** The page that comes after the time is over is still the old one; the next one is new. */
  const settle = async (path: string, text: string) => expect.poll(async () => (await (await fetch(`${site}/${path}`)).text()).includes(text), { timeout: 25_000, intervals: [700] }).toBe(true)

  test('shows up by itself, everywhere', async () => {
    answer = () => [200, [item('9.9.9', { prerelease: true }), item('2.5.0'), item(VERSION.number)]]
    for (const l of [0, 1, 2]) for (const p of [PAGES.home, PAGES.download, PAGES.security, PAGES.news, PAGES.legal]) await settle(p[l], '2.5.0')
    const html = await (await fetch(`${site}/en/download`)).text()
    expect(html).toContain(`${REPO}/releases/download/v2.5.0/RE-NASCIDO.exe`); expect(html).toContain(A); expect(html).not.toContain('9.9.9')
  })
  test('is not lost when GitHub does not answer', async () => {
    answer = () => [500, {}]
    for (let i = 0; i < 6; i++) {
      const r = await fetch(`${site}/en/download`); expect(r.status).toBe(200); expect(await r.text()).toContain('/v2.5.0/RE-NASCIDO.exe')
      await new Promise((f) => setTimeout(f, 900))
    }
  })
})
