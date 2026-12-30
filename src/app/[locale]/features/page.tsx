import type { Metadata } from 'next'
import { hasLocale, useLocale, useTranslations } from 'next-intl'
import type { ReactNode } from 'react'
import { Bench, BenchState, Settings } from '@/components/Features/Bench'
import { Index } from '@/components/Features/Index'
import { GROUPS, show, type Group } from '@/components/Features/settings'
import { Speak, Still, Tour, type Area, type Shot } from '@/components/Features/Tour'
import { Block, Page } from '@/components/Page'
import { Download } from '@/components/parts'
import { Screen } from '@/components/Screen'
import { Link } from '@/i18n/navigation'
import { routing } from '@/i18n/routing'
import { ISSUES } from '@/project'
import { pageMeta } from '@/seo'
import s from './page.module.css'

export async function generateMetadata({ params }: PageProps<'/[locale]/features'>): Promise<Metadata> {
  const { locale } = await params
  return hasLocale(routing.locales, locale) ? pageMeta(locale, '/features', 'features') : {}
}

/** The functions in the order of the page. Each group is a stretch of the index. */
const INDEX = [['menu', 'bots', 'difficulty', 'custom'], ['host', 'join', 'password', 'friends'], ['panel', 'look', 'source', 'account', 'pass', 'achievements'], ['test', 'controller', 'languages', 'update']]

/** Rows k to k + n of a screen of the launcher, which stands on a grid of 45.33 pixels, and the same for the F8 panel. */
const row = (k: number, n = 1): Area => [71, 157 + 45.33 * k, 599, 45.33 * n]
const f8 = (top: number, n = 1): Area => [833, top, 384, 40 + 43.9 * (n - 1)]
type Step = [shot: string, area?: Area]
/** What is worth seeing of each screen, when it is not the whole list. */
const FRAMES: Record<string, Partial<Shot>> = {
  setup: { to: 355 }, 'play-ready': { to: 488 }, 'host-closed': { to: 443 }, 'host-room': { to: 626 }, friend: { to: 352 }, join: { to: 262 }, friends: { to: 396 }, host: { to: 445 }, achievements: { to: 612 }, advanced: { to: 532 }, 'options-game': { to: 578 }, 'options-system': { to: 610 },
  'test-everything': { v: 700, from: 92, to: 436 }, 'overlay-bots': { x: 758, y: 80, v: 520, from: 80, to: 640 }, 'overlay-friends': { x: 758, y: 80, v: 520 }, 'f8-guest': { x: 0, v: 440, w: 440, h: 326 },
}

export default function Features() {
  const t = useTranslations('page-features'), locale = useLocale(), lang = locale.slice(0, 2)
  const tags = {
    b: (c: ReactNode) => <b>{c}</b>,
    difficulty: (c: ReactNode) => <a href="#difficulty">{c}</a>, source: (c: ReactNode) => <a href="#source">{c}</a>, issues: (c: ReactNode) => <a href={ISSUES}>{c}</a>,
    security: (c: ReactNode) => <Link href="/security">{c}</Link>, trouble: (c: ReactNode) => <Link href="/troubleshooting">{c}</Link>,
  }

  const shot = (name: string, l = lang): Shot => ({ id: `${name}-${l}`, alt: t(`alts.${name}`), ...FRAMES[name] })
  const shots = (...names: string[]) => names.map((n) => shot(n))
  const on = (screen: string, area?: Area) => ({ 'data-screen': `${screen}-${lang}`, 'data-area': area?.join(' ') })

  /** Paragraphs of a part. The step of the same place says what the picture shows while it is read. */
  const rows = (part: string, steps: (Step | undefined)[]) => steps.map((step, i) => (
    <div key={i} className={s.step} {...step && on(...step)}>
      <h3>{t(`${part}.rows.${i}.0`)}{t.raw(`${part}.rows.${i}`)[1] && <span>{t(`${part}.rows.${i}.1`)}</span>}</h3>
      <p>{t.rich(`${part}.rows.${i}.2`, tags)}</p>
    </div>
  ))
  /** A function: title, what it is for, its screen and its rows. */
  const part = (id: string, first: Step, steps: Step[], after?: ReactNode) => (
    <div key={id} className={s.part} {...on(...first)}>
      <Block id={id} title={t(`${id}.title`)} intro={<p>{t(`${id}.intro`)}</p>} wide>
        <Still shot={shot(first[0])} area={first[1]} />
        {rows(id, steps)}
        {after}
      </Block>
    </div>
  )
  const note = (id: string) => <p className={s.note}>{t.rich(`${id}.note`, tags)}</p>
  const more = (id: string) => <div className={s.more}><h3>{t(`${id}.more`)}</h3><ul>{(t.raw(`${id}.list`) as string[]).map((x, i) => <li key={x}>{t.rich(`${id}.list.${i}`, tags)}</li>)}</ul></div>
  const levels = t.raw('bench.levels') as string[]

  return (
    <Page title={t('title')} lead={<p>{t('lead')}</p>} words="features" still="still-page-features" mood="precinct" aside={<div className={s.get}><Download /></div>}>
      <div className={s.layout}>
        <Index label={t('index.label')} items={INDEX.flatMap((g) => g.map((id, i) => ({ id, name: t(`index.names.${id}`), first: !i })))} />
        <div className={s.contents}>
          <div className={s.part}>
            <Block id="menu" title={t('menu.title')} intro={<p>{t('menu.intro')}</p>}>
              <Screen name="menu" alt={t('alts.menu')} sizes="(max-width: 1179px) 100vw, 1440px" preload className={s.whole} />
              <p className="caption">{t('caption')}</p>
              <dl className={s.menu}>
                {(t.raw('menu.items') as string[][]).map(([name, text, id]) => <div key={name}><dt>{id ? <a href={`#${id}`}>{name}</a> : name}</dt><dd>{text}</dd></div>)}
              </dl>
            </Block>
          </div>

          <Tour shots={shots('setup', 'play-ready', 'options-bots-who')}>
            <div className={s.part} {...on('setup')}>
              <h3 className={s.sub}>{t('setup.title')}</h3>
              <p className={s.intro}>{t('setup.intro')}</p>
              <Still shot={shot('setup')} area={row(0, 2)} />
              {rows('setup', [['setup', row(0)], ['setup', row(1)], ['setup', row(3)]])}
            </div>
            {part('bots', ['play-ready'], [['play-ready', row(0)], ['play-ready', row(1)], ['play-ready', row(2)], ['play-ready', row(3)], ['play-ready', row(6)], ['options-bots-who', row(6, 4)]], more('bots'))}
          </Tour>

          <BenchState>
            <div className={s.part}>
              <Block id="difficulty" title={t('difficulty.title')} intro={<p>{t('difficulty.intro')}</p>}>
                <Bench />
                <p className="caption">{t('benchNote')}</p>
              </Block>
            </div>
            <div className={s.part}>
              <Block id="custom" title={t('custom.title')} intro={<><p>{t('custom.intro')}</p><p>{t('custom.try')}</p></>}>
                <Settings />
                <details className={s.table}>
                  <summary className="row">{t('table.open')}</summary>
                  <div>
                    <table>
                      <thead><tr><th scope="col">{t('table.setting')}</th>{levels.map((x) => <th key={x} scope="col">{x}</th>)}</tr></thead>
                      {(Object.keys(GROUPS) as Group[]).map((g) => (
                        <tbody key={g}>
                          <tr><th scope="rowgroup" colSpan={5}>{t(`bench.groups.${g}`)}</th></tr>
                          {GROUPS[g].map((x) => <tr key={x.id}><th scope="row">{t(`bench.names.${x.id}`)}</th>{x.from.map((v, i) => <td key={i}>{show(x, v, locale, levels)}</td>)}</tr>)}
                        </tbody>
                      ))}
                    </table>
                  </div>
                </details>
              </Block>
            </div>
          </BenchState>

          <Tour shots={shots('host-closed', 'request', 'host', 'join', 'host-room', 'friends', 'friend')}>
            {part('host', ['host-closed'], [['host-closed', row(0)], ['host-closed', row(5)], ['request', row(0)], ['request', row(2)], ['host', row(5, 3)], ['request', row(7)], ['request', row(9)], ['request']], <p className={s.note}><Link className="link" href="/download">{t('host.link')}</Link></p>)}
            {part('join', ['join'], [['join', row(0)], ['join', row(1)], ['join', row(0)], ['join'], ['join']])}
            {part('password', ['host-room', row(3)], [['host-room', row(5, 3)], ['host-room', row(3)], ['host-room', row(3)], ['host-room', row(3)]])}
            {part('friends', ['friends'], [['friends', row(0, 3)], ['friend', row(0)], ['friend', row(1)], ['friends', row(4)], ['friend', row(2)], ['friend', row(3)]])}
          </Tour>

          <div className={s.part}>
            <Block id="panel" title={t('panel.title')} intro={<p>{t('panel.intro')}</p>}>
              <Screen name="overlay-friends" alt={t('alts.overlay-friends')} sizes="(max-width: 620px) 180vw, (max-width: 1179px) 100vw, 1440px" className={`${s.whole} ${s.overlay}`} />
              <p className="caption">{t('panel.caption')}</p>
              <div className={s.after}><Tour shots={shots('overlay-bots', 'overlay-friends', 'f8-guest')}>
                <Still shot={shot('overlay-bots')} area={f8(440)} />
                {rows('panel', [['overlay-bots', f8(440)], ['overlay-bots', f8(308, 3)], ['overlay-bots', f8(484)], ['overlay-friends', f8(317, 2)], ['overlay-friends', f8(449)], ['overlay-friends'], ['f8-guest']])}
                {note('panel')}
              </Tour></div>
            </Block>
          </div>

          <Tour shots={shots('options-game', 'achievements')}>
            {part('look', ['options-game', row(2, 2)], [['options-game', row(2)], ['options-game', row(3)]], note('look'))}
            {part('source', ['options-game', row(1)], [['options-game', row(1)], ['options-game', row(1)]], more('source'))}
            {part('account', ['options-game', row(5)], [['options-game', row(5)], ['options-game', row(5)]], more('account'))}
            {part('pass', ['options-game', row(6, 2)], [['options-game', row(6)], ['options-game', row(7)]], note('pass'))}
            {part('achievements', ['achievements'], [['achievements', row(0)], ['achievements', row(3, 7)], ['achievements'], ['achievements']], (
              <details className={s.list}>
                <summary className="row">{t('achievements.open')}</summary>
                <dl>{(t.raw('achievements.list') as string[][]).map(([name, how]) => <div key={name}><dt>{name}</dt><dd>{how}</dd></div>)}</dl>
              </details>
            ))}
          </Tour>

          <Tour shots={[...shots('options-system', 'test-everything', 'advanced'), ...['pt', 'en', 'es'].filter((l) => l !== lang).map((l) => shot('options-system', l))]}>
            {part('test', ['test-everything'], [0, 1, 2, 3].map((k): Step => ['test-everything', [71, 106 + 45.33 * k, 700, 45.33]]).concat([['test-everything', [71, 106 + 45.33 * 4, 700, 45.33 * 2]], ['test-everything', [71, 106 + 45.33 * 6, 700, 45.33]]]), note('test'))}
            {part('controller', ['options-system', row(3, 4)], [3, 4, 5, 6].map((k): Step => ['options-system', row(k)]), (
              <table className={s.keys}>
                <caption>{t('controller.keys.title')}</caption>
                <thead><tr>{(t.raw('controller.keys.head') as string[]).map((x) => <th key={x} scope="col">{x}</th>)}</tr></thead>
                <tbody>{(t.raw('controller.keys.rows') as string[][]).map(([what, ...how]) => <tr key={what}><th scope="row">{what}</th>{how.map((x) => <td key={x}>{x}</td>)}</tr>)}</tbody>
              </table>
            ))}
            <Speak className={s.part} label={t('languages.speak')} names={t.raw('languages.names')} area={row(0)} shots={Object.fromEntries(['pt', 'en', 'es'].map((l) => [l, shot('options-system', l)]))}>
              <Block id="languages" title={t('languages.title')} intro={<p>{t('languages.intro')}</p>} wide>{rows('languages', [undefined])}</Block>
            </Speak>
            {part('update', ['options-system', row(8, 2)], [['options-system', row(8)], ['options-system', row(10)], ['options-system'], ['options-system']], (
              <div className={s.part} {...on('advanced')}>
                <h3 className={s.sub} id="advanced">{t('update.advanced.title')}</h3>
                <p className={s.intro}>{t('update.advanced.intro')}</p>
                <Still shot={shot('advanced')} />
                {rows('update.advanced', [0, 1, 3, 4, 5, 7].map((k): Step => ['advanced', row(k)]))}
              </div>
            ))}
          </Tour>
        </div>
      </div>
    </Page>
  )
}
