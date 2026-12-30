import type { Metadata } from 'next'
import { getTranslations } from 'next-intl/server'
import { getPathname } from '@/i18n/navigation'
import { routing, type Route } from '@/i18n/routing'

type Locale = (typeof routing.locales)[number]

/** The way Open Graph names a language. */
export const TERRITORY = { 'pt-BR': 'pt_BR', en: 'en_US', es: 'es_ES' } as const

/** Address of a page in one language. */
export const address = (locale: Locale, route: Route) => getPathname({ locale, href: route })

/** Title, description and the same page in the other languages. `ns` = file of the page in messages, which has meta.title and meta.description. */
export async function pageMeta(locale: Locale, route: Route, ns: string): Promise<Metadata> {
  const t = await getTranslations({ locale, namespace: `page-${ns}.meta` }), title = t('title'), description = t('description')
  return {
    title, description,
    alternates: { canonical: address(locale, route), languages: { ...Object.fromEntries(routing.locales.map((l) => [l, address(l, route)])), 'x-default': address('en', route) } },
    openGraph: { type: 'website', siteName: 'RE:NASCIDO', title, description, url: address(locale, route), locale: TERRITORY[locale], images: [{ url: `/social-${locale.slice(0, 2)}.jpg`, width: 1200, height: 630 }] },
  }
}
