/**
 * The published version when GitHub does not answer while the site is being built. In every other case src/release.ts reads the
 * real one, so this may be old. Keep it at the last version anyway.
 */
export const VERSION = {
  number: '1.0.2',
  /** Size of the published file, in MB. */
  megabytes: 11.4,
  /** Published with the file. Anyone can compare it with the file they got. */
  sha256: 'f73e56a50bf6c26160997f25ed891a20c1d5f8f7d33fa6f90401d08790e8e24b',
  page: 'https://github.com/juliocesar-jc/re-nascido/releases/tag/v1.0.2',
  date: '2026-12-30',
  file: 'https://github.com/juliocesar-jc/re-nascido/releases/download/v1.0.2/RE-NASCIDO.exe',
}
/** The version that the texts were checked against. The links to the code go to it, because its paths are the ones in the texts. */
export const DESCRIBED = '1.0.0'
/** Private contact of the project, for requests that must not be public. Read on the server only, and never written in the code. */
export const CONTACT = process.env.CONTACT_EMAIL ?? null

export const REPO = 'https://github.com/juliocesar-jc/re-nascido'
export const ISSUES = `${REPO}/issues`
/** False while the site is a private preview: search engines stay out. */
export const OPEN = process.env.NEXT_PUBLIC_OPEN === '1'
/** Set to null to take the trailer off the site. */
export const TRAILER: string | null = '77dyty4q0oo'
/** Public address, read on the server only. */
export const SITE = process.env.NEXT_PUBLIC_SITE ?? (process.env.VERCEL_PROJECT_PRODUCTION_URL ? `https://${process.env.VERCEL_PROJECT_PRODUCTION_URL}` : 'http://localhost:3471')
