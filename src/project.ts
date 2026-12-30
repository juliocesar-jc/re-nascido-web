/** Everything that changes when a version comes out is here. */
export const VERSION = {
  number: '1.0.0',
  /** Size of the published file, in MB. */
  megabytes: 11.1,
  /** Published with the file. Anyone can compare it with the file they got. */
  sha256: '719e336f23d54a2357a73c1049c04eecb0117cf9bfe8e29061a33dbfcb4c308e',
  page: 'https://github.com/juliocesar-jc/re-nascido/releases/tag/v1.0.0',
  date: '2026-12-30',
  file: 'https://github.com/juliocesar-jc/re-nascido/releases/download/v1.0.0/RE-NASCIDO.exe',
}

export const REPO = 'https://github.com/juliocesar-jc/re-nascido'
export const ISSUES = `${REPO}/issues`
/** False while the site is a private preview: search engines stay out. */
export const OPEN = process.env.NEXT_PUBLIC_OPEN === '1'
/** Set to null to take the trailer off the site. */
export const TRAILER: string | null = '77dyty4q0oo'
/** Public address, read on the server only. */
export const SITE = process.env.NEXT_PUBLIC_SITE ?? (process.env.VERCEL_PROJECT_PRODUCTION_URL ? `https://${process.env.VERCEL_PROJECT_PRODUCTION_URL}` : 'http://localhost:3471')
