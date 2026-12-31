import type { Metadata } from 'next'
import { notFound } from 'next/navigation'
import { hasLocale } from 'next-intl'
import { getTranslations } from 'next-intl/server'
import type { ReactNode } from 'react'
import { Print } from '@/components/Legal/Print'
import { Summary } from '@/components/Legal/Summary'
import { Block, Page } from '@/components/Page'
import { Link } from '@/i18n/navigation'
import { routing } from '@/i18n/routing'
import { CONTACT, ISSUES, REPO } from '@/project'
import { getRelease } from '@/release'
import { pageMeta } from '@/seo'
import s from './page.module.css'

/** One sheet of paper for each subject. The names are also the addresses of the articles: other pages may link to /legal#visits. */
const SHEETS = {
  about: ['project', 'capcom', 'trademarks', 'game'],
  terms: ['license', 'use', 'removal'],
  privacy: ['hosting', 'visits', 'tab', 'outside'],
  data: ['program', 'rights'],
}
const ARTICLES = Object.values(SHEETS).flat(), TOTAL = Object.keys(SHEETS).length + 1

export async function generateMetadata({ params }: PageProps<'/[locale]/legal'>): Promise<Metadata> {
  const { locale } = await params
  return hasLocale(routing.locales, locale) ? pageMeta(locale, '/legal', 'legal') : {}
}

/** The pencil of who read the document before: a stroke in the margin, by the part that matters. */
const Pencil = () => <svg className={s.pencil} viewBox="0 0 10 100" preserveAspectRatio="none" aria-hidden="true"><path d="M6 1C3.500 18 7 32 5.200 50S3.600 82 5.600 99" /><path d="M7 3C5 22 7.600 38 6 55S5 84 6.600 96" /></svg>

/** Notice and privacy as a typewritten document: the summary at the side leads to the articles, and the sheets print in black on white. */
export default async function Legal({ params }: PageProps<'/[locale]/legal'>) {
  const { locale } = await params
  if (!hasLocale(routing.locales, locale)) notFound()
  const t = await getTranslations({ locale, namespace: 'page-legal' }), lang = locale.slice(0, 2), version = (await getRelease()).number
  const day = (iso: string) => new Intl.DateTimeFormat(locale, { dateStyle: 'long', timeZone: 'UTC' }).format(new Date(iso))
  const changes = t.raw('changes.list') as [string, string][]

  const out = (href: string) => function Out(c: ReactNode) { return <a href={href}>{c}</a> }
  const tags = {
    issues: out(ISSUES), license: out(`${REPO}/blob/main/LICENSE`),
    eula: out('https://store.steampowered.com/eula/1236300_eula_0'), steam: out('https://store.steampowered.com/subscriber_agreement/'),
    githubCopyright: out(`https://docs.github.com/${lang}/site-policy/content-removal-policies/guide-to-submitting-a-dmca-takedown-notice`), vercelCopyright: out('https://vercel.com/legal/dmca-policy'), youtubeCopyright: out(`https://support.google.com/youtube/answer/2807622?hl=${locale}`),
    vercelPrivacy: out('https://vercel.com/legal/privacy-notice'), analytics: out('https://vercel.com/docs/analytics/privacy-policy'), google: out(`https://policies.google.com/privacy?hl=${locale}`),
    githubPrivacy: out(`https://docs.github.com/${lang}/site-policy/privacy-policies/github-general-privacy-statement`),
    anpd: out('https://www.gov.br/anpd/pt-br'), edpb: out('https://www.edpb.europa.eu/about-edpb/our-members_en'),
    hosting: out('#hosting'), visits: out('#visits'),
    security: (c: ReactNode) => <Link href="/security">{c}</Link>,
    k: (c: ReactNode) => <code>{c}</code>,
  }
  const foot = (n: number) => <p className={s.foot}><span>{t('sheet', { n, total: TOTAL })}</span><a href="#summary">{t('summary.back')}</a></p>

  return (
    <Page title={t('title')} lead={t('lead')} words="legal" still="still-page-legal" mood="paper">
      <Block id="summary" title={t('summary.title')} intro={<><p>{t('summary.text')}</p><Print>{t('summary.print')}</Print></>}>
        <div className={s.desk}>
          <Summary label={t('summary.nav')} items={ARTICLES.map((id) => ({ id, text: t(`articles.${id}.summary`) }))} />
          <article className={s.document}>
            {Object.entries(SHEETS).map(([sheet, articles], i) => (
              <section key={sheet} className={s.sheet} aria-labelledby={`sheet-${sheet}`}>
                {i === 0 && (
                  <dl className={s.form}>
                    {(t.raw('form') as string[][]).map(([label], n) => <div key={label}><dt>{label}</dt><dd>{t.rich(`form.${n}.1`, { ...tags, version, date: day(changes[0][0]) })}</dd></div>)}
                  </dl>
                )}
                <h2 id={`sheet-${sheet}`}>{t(`sheets.${sheet}`)}</h2>
                {articles.map((id) => {
                  const at = `articles.${id}`
                  return (
                    <section key={id} id={id} className={s.article}>
                      <h3>
                        <span className={s.number}>{ARTICLES.indexOf(id) + 1}.<svg viewBox="0 0 64 48" preserveAspectRatio="none" aria-hidden="true"><path pathLength="1" d="M40 5C20 1 5 11 5 25c1 14 14 20 29 19 16-1 26-9 25-21C57 9 42 3 24 7" /></svg></span> {t(`${at}.name`)}
                      </h3>
                      <p className={s.key}><Pencil />{t(`${at}.key`)}</p>
                      {(t.raw(`${at}.body`) as (string | string[])[]).map((part, n) => Array.isArray(part)
                        ? <ul key={n}>{part.map((_, m) => <li key={m}>{t.rich(`${at}.body.${n}.${m}`, tags)}</li>)}</ul>
                        : <p key={n}>{t.rich(`${at}.body.${n}`, tags)}</p>)}
                      {CONTACT && t.has(`private.${id}`) && <p>{t.rich(`private.${id}`, { mail: () => <a href={`mailto:${CONTACT}`}>{CONTACT}</a> })}</p>}
                    </section>
                  )
                })}
                {foot(i + 1)}
              </section>
            ))}
            <section className={s.sheet} aria-labelledby="changes">
              <h2 id="changes">{t('sheets.changes')}</h2>
              <p>{t('changes.text')}</p>
              <table>
                <thead><tr><th scope="col">{t('changes.date')}</th><th scope="col">{t('changes.what')}</th></tr></thead>
                <tbody>{changes.map(([date, text]) => <tr key={date + text}><td><time dateTime={date}>{day(date)}</time></td><td>{text}</td></tr>)}</tbody>
              </table>
              {foot(TOTAL)}
            </section>
          </article>
        </div>
      </Block>
    </Page>
  )
}
