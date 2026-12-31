import type { Metadata } from 'next'
import type { ReactNode } from 'react'
import { notFound } from 'next/navigation'
import { hasLocale } from 'next-intl'
import { getTranslations } from 'next-intl/server'
import { Questions, type Topic } from '@/components/Faq/Questions'
import { Block, Page } from '@/components/Page'
import { Screen } from '@/components/Screen'
import { Link } from '@/i18n/navigation'
import { routing, type Route } from '@/i18n/routing'
import { ISSUES, REPO, SITE } from '@/project'
import { address, pageMeta } from '@/seo'
import s from './page.module.css'

/** Order of the page. The ids are the permanent addresses: the same in every language, never renamed. */
const TOPICS = {
  game: ['what-it-does', 'game-included', 'steam-or-folder', 'game-version'],
  project: ['official', 'who', 'price', 'public-server', 'takedown'],
  alone: ['alone', 'bots', 'map-and-time', 'offline'],
  friends: ['friends', 'hosting', 'how-many', 'ip', 'passcode', 'host-leaves'],
  account: ['progress', 'premium-pass', 'max-account', 'achievements'],
  safety: ['windows-warning', 'antivirus', 'changes', 'privacy', 'strangers', 'steam-account'],
  everyday: ['languages', 'controller', 'linux', 'mods'],
  upkeep: ['update', 'remove', 'share'],
}
/** Answers with a screen of the launcher. */
const SCREENS: Record<string, string> = { 'steam-or-folder': 'options-game', alone: 'play-with-bots', hosting: 'request', achievements: 'achievements' }

/* tags of the texts that are links */
const INSIDE = { features: '/features', download: '/download', news: '/whats-new', security: '/security', legal: '/legal' } satisfies Record<string, Route>
const OUTSIDE = { repo: REPO, issues: ISSUES, release: `${REPO}/releases/latest`, radmin: 'https://www.radmin-vpn.com' }
type Tags<T> = Record<string, (words: T) => T>
const TAGS = [...Object.keys(INSIDE), ...Object.keys(OUTSIDE), 'b']
const plain: Tags<string> = Object.fromEntries(TAGS.map((k) => [k, (c: string) => c]))
const rich: Tags<ReactNode> = {
  ...Object.fromEntries(Object.entries(INSIDE).map(([k, href]) => [k, (c: ReactNode) => <Link href={href}>{c}</Link>])),
  ...Object.fromEntries(Object.entries(OUTSIDE).map(([k, href]) => [k, (c: ReactNode) => <a href={href}>{c}</a>])),
  b: (c) => <b>{c}</b>,
}

export async function generateMetadata({ params }: PageProps<'/[locale]/faq'>): Promise<Metadata> {
  const { locale } = await params
  return hasLocale(routing.locales, locale) ? pageMeta(locale, '/faq', 'questions') : {}
}

export default async function Faq({ params }: PageProps<'/[locale]/faq'>) {
  const { locale } = await params
  if (!hasLocale(routing.locales, locale)) notFound()
  const t = await getTranslations({ locale, namespace: 'page-questions' })
  const parts = (id: string) => (t.raw(`items.${id}.a`) as string[]).map((_, i) => `items.${id}.a.${i}`)
  const topics: Topic[] = Object.entries(TOPICS).map(([topic, ids]) => ({
    id: topic, name: t(`groups.${topic}`),
    items: ids.map((id) => ({
      id, question: t(`items.${id}.q`), words: t(`items.${id}.words`),
      text: parts(id).map((k) => t.markup(k, plain)).join(' '),
      answer: <>{parts(id).map((k) => <p key={k}>{t.rich(k, rich)}</p>)}{SCREENS[id] && <><Screen name={SCREENS[id]} alt={t(`items.${id}.alt`)} sizes="(max-width: 900px) 160vw, 1100px" /><p className="caption">{t('caption')}</p></>}</>,
    })),
  }))
  // the same questions and answers, for search engines
  const url = SITE + address(locale, '/faq')
  const data = {
    '@context': 'https://schema.org', '@type': 'FAQPage', url, inLanguage: locale, name: t('title'),
    mainEntity: topics.flatMap((x) => x.items).map((x) => ({ '@type': 'Question', name: x.question, url: `${url}#${x.id}`, acceptedAnswer: { '@type': 'Answer', text: x.text } })),
  }
  return (
    <Page title={t('title')} lead={<p>{t('lead')}</p>} words="questions" still="still-page-questions" mood="lantern">
      <script type="application/ld+json" dangerouslySetInnerHTML={{ __html: JSON.stringify(data).replace(/</g, '\\u003c') }} />
      <Questions topics={topics} />
      <Block id="ask" title={t('end.title')} intro={<><p>{t('end.text')}</p><p>{t('end.note')}</p></>}>
        <p className={s.doors}><Link className="link" href="/troubleshooting">{t('end.troubleshooting')}</Link><a className="link" href={ISSUES}>{t('end.issues')}</a></p>
      </Block>
    </Page>
  )
}
