import { Analytics } from '@vercel/analytics/next'
import type { Metadata, Viewport } from 'next'
import localFont from 'next/font/local'
import { notFound } from 'next/navigation'
import { hasLocale, NextIntlClientProvider } from 'next-intl'
import { getMessages, getTranslations } from 'next-intl/server'
import { Panel } from '@/components/parts'
import { Motion } from '@/motion'
import { common } from '@/i18n/common'
import { getPathname } from '@/i18n/navigation'
import { routing } from '@/i18n/routing'
import { OPEN, SITE } from '@/project'
import { ReleaseProvider } from '@/components/Release'
import { getRelease } from '@/release'
import { TERRITORY } from '@/seo'
import '../globals.css'

const cutive = localFont({ src: '../../fonts/Cutive-Regular.woff2', variable: '--f-cutive', display: 'swap', adjustFontFallback: false })
const saira = localFont({ src: '../../fonts/SairaSemiCondensed-Regular.woff2', variable: '--f-saira', display: 'swap' })
const hind = localFont({
  src: [{ path: '../../fonts/Hind-Regular.woff2', weight: '400' }, { path: '../../fonts/Hind-Medium.woff2', weight: '500' }],
  variable: '--f-hind', display: 'swap',
})

export const viewport: Viewport = { themeColor: '#000000', colorScheme: 'dark' }

/** Anything else is not a language of the site. */
export const dynamicParams = false

export function generateStaticParams() {
  return routing.locales.map((locale) => ({ locale }))
}

export async function generateMetadata({ params }: LayoutProps<'/[locale]'>): Promise<Metadata> {
  const { locale } = await params
  if (!hasLocale(routing.locales, locale)) return {}
  const t = await getTranslations({ locale, namespace: 'meta' })
  const url = (l: (typeof routing.locales)[number]) => getPathname({ locale: l, href: '/' })
  return {
    metadataBase: new URL(SITE),
    title: { default: t('title'), template: '%s | RE:NASCIDO' },
    description: t('description'),
    alternates: { canonical: url(locale), languages: { 'pt-BR': url('pt-BR'), en: url('en'), es: url('es'), 'x-default': '/' } },
    openGraph: { type: 'website', siteName: 'RE:NASCIDO', title: t('title'), description: t('description'), url: url(locale), locale: TERRITORY[locale], images: [{ url: `/social-${locale.slice(0, 2)}.jpg`, width: 1200, height: 630 }] },
    twitter: { card: 'summary_large_image' },
    robots: OPEN ? undefined : { index: false, follow: false },
  }
}

export default async function Layout({ children, params }: LayoutProps<'/[locale]'>) {
  const { locale } = await params
  if (!hasLocale(routing.locales, locale)) notFound()
  return (
    <html lang={locale} className={`${cutive.variable} ${saira.variable} ${hind.variable}`}>
      <body>
        <NextIntlClientProvider messages={common(await getMessages())}>
          <ReleaseProvider release={await getRelease()}>
            <Motion>{children}</Motion>
            <Panel />
          </ReleaseProvider>
        </NextIntlClientProvider>
        {/* counts visits without cookies; the script only exists on Vercel */}
        {process.env.VERCEL && <Analytics />}
      </body>
    </html>
  )
}
