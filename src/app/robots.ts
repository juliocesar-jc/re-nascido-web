import type { MetadataRoute } from 'next'
import { OPEN, SITE } from '@/project'

/** While the site is closed, every page says noindex. Search engines have to be able to read that, so nothing is forbidden here. */
export default function robots(): MetadataRoute.Robots {
  return { rules: { userAgent: '*', allow: '/' }, sitemap: OPEN ? `${SITE}/sitemap.xml` : undefined }
}
