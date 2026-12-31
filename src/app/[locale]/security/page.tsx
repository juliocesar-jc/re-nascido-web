import type { Metadata } from 'next'
import { notFound } from 'next/navigation'
import { hasLocale } from 'next-intl'
import { getTranslations } from 'next-intl/server'
import type { ReactNode } from 'react'
import { Block, Page } from '@/components/Page'
import { Screen } from '@/components/Screen'
import { Check } from '@/components/Security/Check'
import { Paths } from '@/components/Security/Paths'
import { Link } from '@/i18n/navigation'
import { routing } from '@/i18n/routing'
import { DESCRIBED, ISSUES, REPO } from '@/project'
import { getRelease } from '@/release'
import { pageMeta } from '@/seo'
import s from './page.module.css'

/** Parts of the code that this page talks about, in the tag of the version that its texts describe. */
const CODE = [
  ['keeper', 'tree', 'src/internal/keeper'], ['tracker', 'tree', 'src/internal/tracker'], ['firewall', 'blob', 'src/internal/panel/elevate_windows.go'],
  ['door', 'tree', 'src/internal/door'], ['update', 'tree', 'src/internal/update'], ['setup', 'tree', 'src/internal/setup'],
  ['privacy', 'blob', 'src/internal/httpapi/privacy.go'], ['build', 'blob', 'build.ps1'],
] as const
const at = (kind: 'tree' | 'blob', path = '') => `${REPO}/${kind}/v${DESCRIBED}${path && `/${path}`}`
/** A path breaks between folders, never in the middle of a name. */
const code = { c: (x: ReactNode) => <code>{String(x).split(/(?<=.[\\.])(?=\w{4})/).map((part) => <span key={part}>{part}</span>)}</code> }

export async function generateMetadata({ params }: PageProps<'/[locale]/security'>): Promise<Metadata> {
  const { locale } = await params
  return hasLocale(routing.locales, locale) ? pageMeta(locale, '/security', 'safety') : {}
}

export default async function Security({ params }: PageProps<'/[locale]/security'>) {
  const { locale } = await params
  if (!hasLocale(routing.locales, locale)) notFound()
  const t = await getTranslations({ locale, namespace: 'page-safety' }), release = await getRelease()
  const head = t.raw('changes.head') as string[], groups = t.raw('changes.groups') as { name: string; note?: string; rows: string[][] }[]
  const list = (key: string) => t.raw(key) as string[], pairs = (key: string) => t.raw(key) as [string, string][]

  return (
    <Page title={t('title')} lead={<p>{t('lead')}</p>} words="safety" still="still-page-safety" mood="archive" aside={
      <nav className={s.jump} aria-label={t('jump.label')}>{(['paths', 'changes', 'know', 'check'] as const).map((k) => <a key={k} href={`#${k}`}>{t(`jump.${k}`)}</a>)}</nav>
    }>
      <Block id="paths" title={t('paths.title')} intro={<p>{t('paths.intro')}</p>}>
        <Paths />
      </Block>

      <Block id="entry" title={t('entry.title')} intro={<p>{t('entry.intro')}</p>}>
        <div className={s.entry}>
          <div>
            <ol>{pairs('entry.items').map(([name, text]) => <li key={name}><h3>{name}</h3><p>{text}</p></li>)}</ol>
            <p className={s.aside}>{t('entry.note')}</p>
          </div>
          <div><Screen name="request" className={s.zoom} alt={t('entry.alt')} /><p className="caption">{t('entry.caption')}</p></div>
        </div>
      </Block>

      <Block id="changes" title={t('changes.title')} intro={<p>{t('changes.intro')}</p>}>
        {/* the roles repeat what the elements say, because on a phone the table is drawn as a list and would lose them */}
        <table className={s.table} role="table" aria-labelledby="changes">
          <thead role="rowgroup"><tr role="row">{head.map((h) => <th key={h} role="columnheader" scope="col">{h}</th>)}</tr></thead>
          {groups.map((g, i) => (
            <tbody key={g.name} role="rowgroup">
              <tr role="row" className={s.group}><th role="columnheader" scope="rowgroup" colSpan={4}><span className="group-title">{g.name}</span>{g.note && <span className={s.note}>{g.note}</span>}</th></tr>
              {g.rows.map((row, j) => (
                <tr key={row[0]} role="row">
                  <th role="rowheader" scope="row">{row[0]}</th>
                  {[1, 2, 3].map((k) => <td key={k} role="cell"><span className={s.label} aria-hidden="true">{head[k]}</span><span>{t.rich(`changes.groups.${i}.rows.${j}.${k}`, code)}</span></td>)}
                </tr>
              ))}
            </tbody>
          ))}
        </table>
      </Block>

      <Block id="remove" title={t('remove.title')} intro={<p>{t('remove.intro')}</p>}>
        <div className={s.remove}>
          <div><h3>{t('remove.goes')}</h3><ol>{list('remove.goesItems').map((x) => <li key={x}>{x}</li>)}</ol></div>
          <div><h3>{t('remove.stays')}</h3><ul>{list('remove.staysItems').map((x) => <li key={x}>{x}</li>)}</ul></div>
        </div>
      </Block>

      <section className={s.never} aria-labelledby="never">
        <h2 id="never">{t('never.title')}</h2>
        <ul>{list('never.items').map((x) => <li key={x}>{x}</li>)}</ul>
      </section>

      <Block id="know" title={t('know.title')} wide>
        <div className={s.know}>{pairs('know.items').map(([name, text]) => <div key={name}><h3>{name}</h3><p>{text}</p></div>)}</div>
      </Block>

      <Block id="check" title={t('check.title')} intro={<p>{t('check.intro')}</p>}>
        <Check />
        <p className={s.after}><a className="link" href={release.page}>{t('check.release', { version: release.number })}</a></p>
      </Block>

      <Block id="code" title={t('code.title')} intro={<><p>{t('code.intro', { version: DESCRIBED })}</p><p>{t('code.licenseText')}</p></>}>
        <ul className={s.code}>
          {CODE.map(([key, kind, path]) => <li key={key}><a href={at(kind, path)}><span>{t(`code.items.${key}`)}</span><code>{path}</code></a></li>)}
        </ul>
        <p className={s.after}><a className="link" href={at('tree')}>{t('code.all', { version: DESCRIBED })}</a><a className="link" href={at('blob', 'LICENSE')}>{t('code.license')}</a></p>
      </Block>

      <Block id="test" title={t('test.title')} intro={<p>{t('test.text')}</p>}>
        <Screen name="test-everything" className={s.cut} alt={t('test.alt')} sizes="(max-width: 900px) 160vw, 1700px" />
        <p className="caption">{t('test.caption')}</p>
      </Block>

      <Block id="report" title={t('report.title')} intro={
        <>
          <p>{t('report.text')}</p><p>{t('report.logs')}</p>
          <p className={s.after}><a className="link" href={ISSUES}>{t('report.link')}</a><Link className="link" href="/troubleshooting">{t('report.help')}</Link><Link className="link" href="/legal">{t('report.legal')}</Link></p>
        </>
      }>{null}</Block>
    </Page>
  )
}
