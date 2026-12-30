import type { Metadata } from 'next'
import { notFound } from 'next/navigation'
import { hasLocale, useTranslations } from 'next-intl'
import type { ReactNode } from 'react'
import { Block, Page } from '@/components/Page'
import { Ask } from '@/components/Troubleshooting/Ask'
import { Copy } from '@/components/Troubleshooting/Copy'
import { Shot } from '@/components/Troubleshooting/Shot'
import { Triage } from '@/components/Troubleshooting/Triage'
import { routing } from '@/i18n/routing'
import { ISSUES } from '@/project'
import { pageMeta } from '@/seo'
import s from './page.module.css'

/** The sheet for each line of the test, in the order in which the launcher shows them. */
const LINES = ['game-not-found', 'other-mod', 'steam-must-close', 'port-in-use', 'no-vpn', 'firewall-off', 'key-in-use']

export async function generateMetadata({ params }: PageProps<'/[locale]/troubleshooting'>): Promise<Metadata> {
  const { locale } = await params
  return hasLocale(routing.locales, locale) ? pageMeta(locale, '/troubleshooting', 'troubleshooting') : {}
}

export default async function TroubleshootingPage({ params }: PageProps<'/[locale]/troubleshooting'>) {
  if (!hasLocale(routing.locales, (await params).locale)) notFound()
  return <Troubleshooting />
}

function Troubleshooting() {
  const t = useTranslations('page-troubleshooting'), form = t.raw('report.lines') as string[]
  const tags = { b: (c: ReactNode) => <b>{c}</b>, test: (c: ReactNode) => <a href="#tests">{c}</a> }
  return (
    <Page title={t('title')} lead={<p>{t('lead')}</p>} words="troubleshooting" still="still-page-troubleshooting" mood="ward" aside={<Ask top />}>
      <Block id="tests" title={t('tests.title')} intro={<><p>{t.rich('tests.how', tags)}</p><p>{t.rich('tests.result', tags)}</p></>}>
        <figure className={s.tests}>
          <Shot part={['test-everything', 142, 40, 2276, 830]} sizes="(max-width: 999px) 180vw, 1900px" />
          <div className={s.sheets}>
            <p id="lines">{t('tests.head')}</p>
            <ul aria-labelledby="lines">
              {LINES.map((id, i) => <li key={id}><span>{t(`tests.lines.${i}`)}</span><a href={`#${id}`}>{t(`sheets.${id}.name`)}</a></li>)}
            </ul>
          </div>
          <figcaption className="caption">{t('tests.caption')}</figcaption>
        </figure>
        <ul className={s.limits}>{(t.raw('tests.limits') as string[]).map((x, i) => <li key={x}>{t.rich(`tests.limits.${i}`, tags)}</li>)}</ul>
      </Block>

      <Block id="symptoms" title={t('triage.title')} intro={<p>{t('triage.intro')}</p>}>
        <Triage />
      </Block>

      <Block id="report" title={t('report.title')} intro={<p>{t.rich('report.intro', tags)}</p>}>
        <div className={s.report}>
          <div className={s.form}>
            <h3>{t('report.form')}</h3>
            <ul>{form.map((x) => <li key={x}>{x}:</li>)}</ul>
            <div className={s.send}><a className="red" href={ISSUES}>{t('report.button')}</a><Copy text={form.map((x) => `${x}:\n`).join('\n')}>{t('copy.report')}</Copy></div>
          </div>
          <div className={s.notes}>
            <h3>{t('report.attach')}</h3>
            <p>{t.rich('report.attachText', tags)}</p>
            <h3>{t('report.log')}</h3>
            <p>{t.rich('report.logText', tags)}</p>
            <Shot part={['advanced', 142, 526, 1198, 332]} sizes="(max-width: 999px) 200vw, 1200px" />
          </div>
        </div>
      </Block>

      <section className={s.password} aria-labelledby="password">
        <h2 id="password">{t('password.title')}</h2>
        <p>{t('password.text')}</p>
      </section>
    </Page>
  )
}
