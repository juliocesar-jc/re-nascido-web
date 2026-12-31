import Image from 'next/image'
import { useTranslations } from 'next-intl'
import { Compare } from '@/components/Compare'
import { Ecg } from '@/components/Ecg'
import { Explore } from '@/components/Explore'
import { Finale } from '@/components/Finale'
import { Footer } from '@/components/Footer'
import { Highlights } from '@/components/Highlights'
import { Curtain } from '@/components/home/Curtain'
import { Friends } from '@/components/home/Friends'
import { PanelDemo } from '@/components/home/PanelDemo'
import { MedalHud, MedalMark, MedalNotice } from '@/components/Medals'
import { Numbers } from '@/components/Numbers'
import { Bar, Download, Languages, Menu, Trailer } from '@/components/parts'
import { Stages } from '@/components/Stages'
import { Statement } from '@/components/Statement'
import { StationMap } from '@/components/StationMap'
import { Torch } from '@/components/Torch'
import { Passage, Walk } from '@/components/Walk'
import { Link } from '@/i18n/navigation'
import type { Route } from '@/i18n/routing'
import { Reveal } from '@/motion'
import { TRAILER } from '@/project'
import s from './page.module.css'

/**
 * The home page tells one story: the hall goes dark, a server at the front desk brings the light back, three medals open the
 * passage under the statue, and at the other end the station is open again, with the download.
 */
export default function Home() {
  const t = useTranslations()
  const menu = [['features', '/features'], ...(TRAILER ? [['trailer', '#trailer']] : []), ['faq', '/faq'], ['troubleshooting', '/troubleshooting'], ['security', '/security']]
    .map(([k, href]) => { const [name, text] = t.raw(`title.menu.${k}`) as string[]; return { href: href as Route | '#trailer', name, text } })
  return (
    <Stages>
      <a className="skip" href="#download">{t('nav.skip')}</a>
      <Bar><MedalHud /></Bar>
      <main>
        <Walk into>
          <div className={s.rail} aria-hidden="true" />
          <div className={s.corner}><Languages /><Ecg className={s.ecg} /></div>
          <div className={s.title}>
            <div className={s.dashes} aria-hidden="true" />
            <Image className={s.logo} src="/logo.webp" alt="RE:NASCIDO" width={1200} height={321} sizes="(max-width: 760px) 90vw, 600px" preload />
            <h1>{t('title.h1')}</h1>
            <p className={s.lead}>{t('title.lead')}</p>
            <Download />
            <Menu items={menu} />
          </div>
          <p className={s.fan}>{t('title.fan')}</p>
        </Walk>
        <Explore from="focus" />

        <Curtain>
          <Highlights />
          <MedalMark medal="lion" />
          <Friends />
          <PanelDemo />
          <MedalMark medal="unicorn" />
          <Numbers />
          <Statement line="on" />
          <Compare />
          {TRAILER && (
            <section className={s.trailer} id="trailer" aria-labelledby="trailer-title">
              <Reveal lines><h2 className={s.big} id="trailer-title">{t('trailer.title')}</h2></Reveal>
              <Trailer />
              <p className="caption">{t('trailer.credit')} <a className={s.policy} href="https://policies.google.com/privacy">{t('trailer.policy')}</a></p>
            </section>
          )}
          <Torch notes={[0, 1]}>
            <section className={s.changes} aria-labelledby="changes">
              <div>
                <Reveal lines><h2 className={s.big} id="changes">{t('security.title')}</h2></Reveal>
                <p>{t('security.text')}</p>
                <Link className="link" href="/security">{t('security.link')}</Link>
              </div>
              <ul>{(t.raw('security.items') as string[]).map((x) => <li key={x}><Reveal>{x}</Reveal></li>)}</ul>
            </section>
          </Torch>
          <section className={s.faq} aria-labelledby="faq">
            <Reveal lines><h2 className={s.big} id="faq">{t('faq.title')}</h2></Reveal>
            <div>
              {(t.raw('faq.items') as string[][]).map(([q, r], i) => <details key={q} name="faq" open={!i || undefined}><summary className="row">{q}</summary><p>{r}</p></details>)}
              <Link className="link" href="/faq">{t('faq.link')}</Link>
            </div>
          </section>
          <MedalMark medal="maiden" />
        </Curtain>

        <Passage into />
        <Finale from="dark" />
      </main>
      <Curtain last>
        <StationMap />
        <Statement line="end" />
        <Footer />
      </Curtain>
      <MedalNotice />
    </Stages>
  )
}
