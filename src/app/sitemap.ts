import type { MetadataRoute } from 'next'
import { routing, type Route } from '@/i18n/routing'
import { OPEN, SITE } from '@/project'
import { address } from '@/seo'

export default function sitemap(): MetadataRoute.Sitemap {
  if (!OPEN) return []
  return (Object.keys(routing.pathnames) as Route[]).flatMap((route) => routing.locales.map((l) => ({
    url: SITE + address(l, route), alternates: { languages: Object.fromEntries(routing.locales.map((x) => [x, SITE + address(x, route)])) },
  })))
}
