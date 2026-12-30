import { notFound } from 'next/navigation'
import * as rootParams from 'next/root-params'
import { hasLocale } from 'next-intl'
import { getRequestConfig } from 'next-intl/server'
import { routing } from './routing'

/** One file for each page, in messages/<locale>. The words of shared.json and home.json live at the root, the others under the name of the page. */
const PAGES = ['features', 'guide', 'troubleshooting', 'questions', 'news', 'safety', 'legal'] as const

export default getRequestConfig(async ({ locale }) => {
  if (!locale) {
    const v = await rootParams.locale()
    if (hasLocale(routing.locales, v)) locale = v
    else notFound()
  }
  const read = async (file: string) => (await import(`../../messages/${locale}/${file}.json`)).default
  const [shared, home, ...pages] = await Promise.all([read('shared'), read('home'), ...PAGES.map(read)])
  return { locale, messages: { ...home, ...shared, ...Object.fromEntries(PAGES.map((p, i) => [`page-${p}`, pages[i]])) } }
})
