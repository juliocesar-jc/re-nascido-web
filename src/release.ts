import { cache } from 'react'
import { REPO, VERSION } from './project'

export type Release = typeof VERSION

/*
 * The published versions of the launcher, read from GitHub. A new release shows up on the site by itself, within the time below:
 * the button, the number, the size, the date and the SHA-256 change together, and nobody has to publish the site again.
 */
const FEED = process.env.RELEASES_URL ?? 'https://api.github.com/repos/juliocesar-jc/re-nascido/releases?per_page=30'
/** 20 minutes: far below the 60 questions an hour that GitHub answers without a key. */
const SECONDS = +(process.env.RELEASES_SECONDS ?? 1200)
const FILE = 'RE-NASCIDO.exe'

const order = (a: string, b: string) => { const x = a.split('.').map(Number), y = b.split('.').map(Number); return y[0] - x[0] || y[1] - x[1] || y[2] - x[2] }
/** True when version `a` came out after `b`. */
export const newer = (a: string, b: string) => order(a, b) < 0

type Asset = { name?: string; size?: number; digest?: string | null; browser_download_url?: string }
type Item = { tag_name?: string; draft?: boolean; prerelease?: boolean; published_at?: string | null; html_url?: string; assets?: Asset[] }

/**
 * One release of the feed. Drafts, test versions and whatever is incomplete or points outside of the project are left out:
 * a page that shows the previous version is right, and a page with half of the new one is not.
 */
export async function readRelease(x: Item, sums: (url: string) => Promise<string>): Promise<Release | null> {
  const number = /^v(\d+\.\d+\.\d+)$/.exec(x?.tag_name ?? '')?.[1]
  if (!number || x.draft || x.prerelease || !x.published_at) return null
  const find = (name: string) => x.assets?.find((a) => a.name === name && a.browser_download_url === `${REPO}/releases/download/v${number}/${name}`)
  const file = find(FILE), list = find('SHA256SUMS.txt')
  if (!file?.size) return null
  let sha256 = /^sha256:([0-9a-f]{64})$/i.exec(file.digest ?? '')?.[1]
  // releases that GitHub did not sum: the project publishes the sums beside the file
  if (!sha256 && list) sha256 = (await sums(list.browser_download_url!).catch(() => '')).split('\n').map((l) => /^([0-9a-f]{64})\s+\*?(.+?)\s*$/i.exec(l)).find((m) => m?.[2] === FILE)?.[1]
  if (!sha256) return null
  return { number, megabytes: Math.round(file.size / 1e5) / 10, sha256: sha256.toLowerCase(), page: `${REPO}/releases/tag/v${number}`, date: x.published_at.slice(0, 10), file: file.browser_download_url! }
}

const ask = async (url: string) => {
  const r = await fetch(url, { headers: { Accept: url === FEED ? 'application/vnd.github+json' : '*/*' }, next: { revalidate: SECONDS }, signal: AbortSignal.timeout(8000) })
  if (!r.ok) throw new Error(`${r.status} from ${new URL(url).host}`)
  return r
}

/** Every published version, the newest first. */
export const getReleases = cache(async (): Promise<Release[]> => {
  try {
    const feed = await (await ask(FEED)).json() as Item[]
    const all = (await Promise.all(feed.map((x) => readRelease(x, async (u) => (await ask(u)).text())))).filter((x) => x !== null)
    if (!all.length) throw new Error('no published version in the feed')
    return all.sort((a, b) => order(a.number, b.number))
  } catch (e) {
    // after the build, a page that fails to renew keeps being served as it was, with the last version that was read
    if (process.env.NODE_ENV === 'production' && process.env.NEXT_PHASE !== 'phase-production-build') throw e
    console.warn(`The version comes from src/project.ts: ${(e as Error).message}`)
    return [VERSION]
  }
})
export const getRelease = async () => (await getReleases())[0]
