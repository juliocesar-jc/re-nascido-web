import type { Metadata } from 'next'
import { notFound } from 'next/navigation'
import { hasLocale } from 'next-intl'
import { getTranslations } from 'next-intl/server'
import { Block, Page } from '@/components/Page'
import { Download } from '@/components/parts'
import { Screen } from '@/components/Screen'
import { Board } from '@/components/WhatsNew/Board'
import { countFixes, VersionLink, VersionNotes, type Fixes } from '@/components/WhatsNew/Notes'
import { VERSIONS } from '@/components/WhatsNew/versions'
import { Link } from '@/i18n/navigation'
import { routing } from '@/i18n/routing'
import { getReleases, newer } from '@/release'
import { pageMeta } from '@/seo'
import s from './page.module.css'

export async function generateMetadata({ params }: PageProps<'/[locale]/whats-new'>): Promise<Metadata> {
  const { locale } = await params
  return hasLocale(routing.locales, locale) ? pageMeta(locale, '/whats-new', 'news') : {}
}

export default async function WhatsNew({ params }: PageProps<'/[locale]/whats-new'>) {
  const { locale } = await params
  if (!hasLocale(routing.locales, locale)) notFound()
  const t = await getTranslations({ locale, namespace: 'page-news' })
  // what came out after the last version written here still shows up, with the way to its notes
  const after = (await getReleases()).filter((x) => newer(x.number, VERSIONS[0].number))
  const sum = (f: (v: (typeof VERSIONS)[number]) => number) => VERSIONS.reduce((n, v) => n + f(v), 0)
  const counts = { new: sum((v) => v.new.length), changed: sum((v) => v.changed.length), fixed: sum((v) => countFixes(t.raw(`${v.key}.fixed`) as Fixes)) }

  return (
    <Page title={t('title')} lead={<p>{t('lead')}</p>} words="news" still="still-page-news" mood="board" aside={<a className={`link ${s.tap}`} href="#updates">{t('jump')}</a>}>
      <Board counts={counts}>{after.map((x) => <VersionLink key={x.number} number={x.number} date={x.date} />)}{VERSIONS.map((v) => <VersionNotes key={v.number} version={v} />)}</Board>

      <Block id="updates" title={t('updates.title')} intro={<p>{t('updates.intro')}</p>}>
        <div className={s.updates}>
          <div className={s.screen}>
            <Screen name="options-system" alt={t('updates.alt')} sizes="(max-width: 860px) 160vw, 60vw" />
            <p className="caption">{t('updates.caption')}</p>
          </div>
          <ol>{[0, 1, 2].map((i) => <li key={i}><p>{t.rich(`updates.steps.${i}`, { b: (c) => <b>{c}</b> })}</p></li>)}</ol>
        </div>
        <div className={s.end}>
          <ul>{(t.raw('updates.notes') as string[]).map((x) => <li key={x}>{x}</li>)}</ul>
          <div><Download /><Link className={`link ${s.tap}`} href="/security">{t('updates.link')}</Link></div>
        </div>
      </Block>
    </Page>
  )
}
