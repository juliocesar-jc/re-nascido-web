import { hasLocale, useFormatter, useLocale, useTranslations } from 'next-intl'
import { Fragment, use, type ReactNode } from 'react'
import { PasswordBox, Warning } from '@/components/Download/Drawings'
import { Path, type Step, type View } from '@/components/Download/Path'
import { Proof } from '@/components/Download/Proof'
import { Ways } from '@/components/Download/Ways'
import { Block, Page } from '@/components/Page'
import { Capture, Download, PanelButton } from '@/components/parts'
import { Link } from '@/i18n/navigation'
import { routing } from '@/i18n/routing'
import { Reveal } from '@/motion'
import { ISSUES } from '@/project'
import { getRelease } from '@/release'
import { pageMeta } from '@/seo'
import s from './page.module.css'

export async function generateMetadata({ params }: PageProps<'/[locale]/download'>) {
  const { locale } = await params
  return hasLocale(routing.locales, locale) ? pageMeta(locale, '/download', 'guide') : {}
}

const RADMIN = 'https://www.radmin-vpn.com/'

/* Places of the launcher, on its grid of 1280 by 720. They are the same in the three languages. */
const ROW = (y: number, rows = 1) => [71, y, 598, rows * 45.3] as [number, number, number, number]
const MENU = (n: number) => [136, 349 + 31 * n, 262, 28] as [number, number, number, number]

/** Words of the program. A way through menus only breaks between one menu and the next. */
const label = (c: ReactNode) => {
  const [first, ...rest] = String(c).split(' > ')
  return <b className={s.label}><span>{first}</span>{rest.map((x) => <Fragment key={x}> &gt; <span>{x}</span></Fragment>)}</b>
}

/** Download and first match: first the file, then the way, one click at a time. */
export default function Guide() {
  const t = useTranslations('page-guide'), f = useFormatter(), short = useLocale().slice(0, 2)
  const tags = {
    p: (c: ReactNode) => <p>{c}</p>, b: label, kbd: (c: ReactNode) => <kbd>{c}</kbd>, code: (c: ReactNode) => <code>{c}</code>,
    dl: (c: ReactNode) => <dl>{c}</dl>, dt: (c: ReactNode) => <dt>{c}</dt>, dd: (c: ReactNode) => <dd>{c}</dd>,
    issue: (c: ReactNode) => <a className={s.inline} href={ISSUES}>{c}</a>, net: (c: ReactNode) => <a className={s.inline} href="#network">{c}</a>, host: (c: ReactNode) => <a className={s.inline} href="#host">{c}</a>,
  }
  /** A step of the texts at `at`, beside a place of a screen or a drawing. */
  const step = (at: string, id: string, view: ReactNode | [name: string, lit?: [number, number, number, number], near?: number, size?: [number, number]]): Step => {
    const k = `${at}.steps.${id}`
    const beside: View = Array.isArray(view)
      ? { src: view[0].includes('/') ? view[0] : `/screens/${view[0]}-${short}.webp`, alt: t(`${k}.alt`), lit: view[1], near: view[2], size: view[3] }
      : { drawing: view }
    return { id, title: t.rich(`${k}.title`, tags), text: t.rich(`${k}.text`, tags), view: beside }
  }
  const caption = t('play.caption'), drawing = t('play.drawing'), release = use(getRelease()), mb = release.megabytes
  const line = (name: string, value: ReactNode, note?: string) => <div><dt>{t(`file.${name}`)}</dt><dd>{value}{note && <small>{note}</small>}</dd></div>

  return (
    <Page title={t('title')} lead={<p>{t('lead')}</p>} words="guide" still="still-page-guide" mood="alert" aside={
      <div className={s.get}>
        <Download final />
        <p>{t('facts', { version: release.number, size: f.number(mb) })}</p>
        <a className="link" href="#play">{t('already')}</a>
      </div>
    }>
      <Block id="file" title={t('file.title')} intro={<p>{t('file.intro')}</p>}>
        <div className={s.file}>
          <div>
            <h3 className="group-title">{t('file.about')}</h3>
            <dl>
              {line('name', 'RE-NASCIDO.exe')}
              {line('version', release.number)}
              {line('size', t('file.sizeValue', { size: f.number(mb) }), t('file.sizeWindows', { size: f.number(mb * 1e6 / 2 ** 20, { maximumFractionDigits: 1 }) }))}
              {line('date', <time dateTime={release.date}>{f.dateTime(new Date(release.date), { dateStyle: 'long', timeZone: 'UTC' })}</time>)}
            </dl>
            <h3 className="group-title">{t('file.need')}</h3>
            <dl>
              {line('windows', t('file.windowsValue'))}
              {line('game', t('file.gameValue'))}
              {line('network', t('file.networkValue'))}
            </dl>
            <p><a className="link" href={release.page}>{t('file.release')}</a></p>
          </div>
          <Proof sha={release.sha256} command={'Get-FileHash .\\RE-NASCIDO.exe'} />
        </div>
      </Block>

      <Block id="open" title={t('open.title')} intro={<p>{t('open.intro')}</p>}>
        <Path caption={caption} drawing={drawing} steps={[
          step('open', 'warning', <Warning more={t('open.steps.warning.more')} run={t('open.steps.warning.run')} alt={t('open.steps.warning.alt')} />),
          step('open', 'install', ['setup']),
          step('open', 'name', ['setup', ROW(157), 2]),
          step('open', 'source', ['setup', ROW(202), 2]),
          step('open', 'ready', ['setup', ROW(292), 2]),
        ]} />
      </Block>

      <Block id="play" title={t('play.title')} intro={<p>{t('play.intro')}</p>}>
        <Ways label="play" caption={caption} drawing={drawing} ways={[
          { id: 'bots', steps: [
            step('play.bots', 'menu', ['menu', MENU(0), 2.1]),
            step('play.bots', 'setup', ['play-ready', ROW(429), 2]),
            step('play.bots', 'game', ['overlay-bots', [826, 180, 396, 68], 2.1]),
            step('play.bots', 'match', ['/shots/street-creature.webp', undefined, 4 / 3]),
          ] },
          { id: 'host', steps: [
            step('play.host', 'menu', ['menu', MENU(1), 2.1]),
            step('play.host', 'server', ['host-closed', ROW(384), 2]),
            step('play.host', 'accept', ['request', ROW(157), 2]),
            step('play.host', 'fill', ['request', ROW(565), 2]),
            step('play.host', 'game', ['host', ROW(384, 3), 2]),
          ] },
          { id: 'join', steps: [
            step('play.join', 'menu', ['menu', MENU(2), 2.1]),
            step('play.join', 'list', ['join', ROW(157), 2]),
            step('play.join', 'wait', ['request', ROW(157), 2]),
            step('play.join', 'game', ['f8-guest', [44, 188, 786, 122], 1.05, [880, 652]]),
          ] },
          { id: 'password', steps: [
            step('play.password', 'server', ['menu', MENU(1), 2.1]),
            step('play.password', 'room', ['host', ROW(293), 2]),
            step('play.password', 'type', <PasswordBox alt={t('play.password.steps.type.alt')} note={t('play.password.steps.type.box')} />),
            step('play.password', 'start', ['join', ROW(202), 2]),
          ] },
        ].map((w) => ({ ...w, name: t(`play.${w.id}.name`), lead: t.rich(`play.${w.id}.lead`, tags) }))} />
      </Block>

      <Block id="network" title={t('network.title')} intro={<p>{t('network.intro')}</p>}>
        <ul className={s.networks}>
          {NETWORKS.map(([id, ink]) => (
            <li key={id}>
              <svg viewBox="0 0 240 112" aria-hidden="true"><path d={ink[0]} /><path d={ink[1]} /></svg>
              <h3>{t(`network.items.${id}.title`)}</h3>
              <div>
                <p>{t.rich(`network.items.${id}.text`, tags)}</p>
                {id === 'radmin' && <p><a className="link" href={RADMIN}>{t('network.items.radmin.link')}</a></p>}
              </div>
            </li>
          ))}
        </ul>
        <p className={s.firewall}>{t('network.firewall')}</p>
      </Block>

      <Block id="panel" title={t('panel.title')} intro={<p>{t('panel.intro')}</p>}>
        <Reveal className={s.overlay}>
          <Capture src={`/screens/overlay-friends-${short}.webp`} alt={t('panel.alt')} w={2560} h={1440} sizes="(max-width: 620px) 230vw, 90vw" />
          <p className="caption">{t('panel.caption')}</p>
        </Reveal>
        <div className={s.panel}>
          <div>
            <h3>{t('panel.does')}</h3>
            <ul>{['accept', 'level', 'match', 'stop'].map((k) => <li key={k}>{t(`panel.list.${k}`)}</li>)}</ul>
            <p>{t.rich('panel.hidden', tags)}</p>
            <div className={s.try}><PanelButton>{t('panel.try')}</PanelButton><p>{t('panel.tryNote')}</p></div>
          </div>
          <table>
            <caption>{t('panel.keys')}</caption>
            <thead><tr>{['action', 'keyboard', 'pad'].map((k) => <th key={k} scope="col">{t(`panel.${k}`)}</th>)}</tr></thead>
            <tbody>
              {['move', 'ok', 'back', 'tab', 'panel'].map((k) => (
                <tr key={k}><th scope="row">{t(`panel.rows.${k}.0`)}</th><td>{t.rich(`panel.rows.${k}.1`, tags)}</td><td>{t.rich(`panel.rows.${k}.2`, tags)}</td></tr>
              ))}
            </tbody>
          </table>
        </div>
      </Block>

      <Block id="keep" title={t('keep.title')}>
        <div className={s.keep}>
          <div><h3>{t('keep.update.title')}</h3>{t.rich('keep.update.text', tags)}</div>
          <div><h3>{t('keep.remove.title')}</h3>{t.rich('keep.remove.text', tags)}<p><Link className="link" href="/security">{t('keep.remove.link')}</Link></p></div>
        </div>
      </Block>

      <Block id="help" title={t('help.title')} intro={<p>{t.rich('help.intro', tags)}</p>}>
        <ul className={s.next}>
          {(['troubleshooting', 'faq'] as const).map((k) => <li key={k}><Link href={`/${k}`}><strong>{t(`help.${k}.0`)}</strong><span>{t(`help.${k}.1`)}</span></Link></li>)}
        </ul>
      </Block>
    </Page>
  )
}

/* Who is where, and what ties the PCs together: the houses in grey, the network in white. */
const house = (x: number, w: number) => `M${x} 42l${w / 2}-28 ${w / 2} 28v50h-${w}z`, pc = (x: number) => `M${x} 54h28v18h-28zM${x + 8} 78h12`, wires = (y: number) => `M34 78v${y - 78}h172v${78 - y}M120 78v${y - 78}`
const NETWORKS = [
  ['radmin', [house(2, 64) + house(88, 64) + house(174, 64), pc(20) + pc(106) + pc(192) + wires(108)]],
  ['other', [house(2, 64) + house(174, 64), pc(20) + pc(192) + 'M34 78v30h172v-30']],
  ['home', [house(38, 164), pc(58) + pc(106) + pc(154) + 'M86 63h20m28 0h20']],
] as const
