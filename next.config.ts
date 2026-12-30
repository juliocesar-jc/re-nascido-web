import { createHash } from 'node:crypto'
import { readdirSync, readFileSync } from 'node:fs'
import type { NextConfig } from 'next'
import createNextIntlPlugin from 'next-intl/plugin'

/** Changes when any file that the 3D loads changes, so that a returning visitor never mixes a new page with an old set. */
const scene = createHash('sha1')
for (const dir of ['public/scene', 'public/screens']) for (const f of readdirSync(dir).sort()) scene.update(f).update(readFileSync(`${dir}/${f}`))

const open = process.env.NEXT_PUBLIC_OPEN === '1'
/** The browser itself keeps the promise of the privacy page: nothing outside of the site is reached, except YouTube after the click. */
const policy = "default-src 'self'; script-src 'self' 'unsafe-inline'; style-src 'self' 'unsafe-inline'; img-src 'self' data:; font-src 'self'; connect-src 'self'; media-src 'self'; frame-src https://www.youtube-nocookie.com; worker-src 'none'; object-src 'none'; base-uri 'self'; form-action 'self'; frame-ancestors 'none'"

const config: NextConfig = {
  // the parent folder has a lock file of its own
  turbopack: { root: import.meta.dirname },
  poweredByHeader: false,
  agentRules: false,
  env: { NEXT_PUBLIC_SCENE: scene.digest('hex').slice(0, 10) },
  experimental: { globalNotFound: true },
  // few sizes, one format and a month of cache: the free plan of Vercel counts every picture it makes
  images: { formats: ['image/webp'], qualities: [75, 90], deviceSizes: [640, 1080, 1920, 2560], imageSizes: [128, 256, 384], minimumCacheTTL: 2678400 },
  async headers() {
    return [
      {
        source: '/:path*',
        headers: [
          { key: 'X-Content-Type-Options', value: 'nosniff' },
          { key: 'X-Frame-Options', value: 'DENY' },
          // YouTube refuses to play without a referrer, so not `no-referrer`
          { key: 'Referrer-Policy', value: 'strict-origin-when-cross-origin' },
          { key: 'Permissions-Policy', value: 'camera=(), microphone=(), geolocation=()' },
          // the development server needs eval and a socket
          ...(process.env.NODE_ENV === 'production' ? [{ key: 'Content-Security-Policy', value: policy }] : []),
          ...(open ? [] : [{ key: 'X-Robots-Tag', value: 'noindex, nofollow' }]),
        ],
      },
      { source: '/:dir(scene|clips|shots|screens|medals|map|ink)/:path*', headers: [{ key: 'Cache-Control', value: 'public, max-age=86400, stale-while-revalidate=604800' }] },
      { source: '/:dir(scene|screens)/:path*', has: [{ type: 'query', key: 'v' }], headers: [{ key: 'Cache-Control', value: 'public, max-age=31536000, immutable' }] },
    ]
  },
}

export default createNextIntlPlugin()(config)
