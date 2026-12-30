'use client'

import Image from 'next/image'
import { useTranslations } from 'next-intl'
import { Link } from '@/i18n/navigation'
import { Scrub } from '../Scrub'
import { useShort } from '../Screen'
import s from './Friends.module.css'

/** Which screen each PC shows in each step. The last step belongs to both: the match itself. */
const LEFT = ['menu', 'join', 'join', 'join'], RIGHT = ['host-closed', 'request', 'request', 'request']

/**
 * Two PCs on one network, and the four moments between "open the server" and the match. The scroll moves the request from one
 * screen to the other; in the end both screens become the same match.
 */
export function Friends() {
  const t = useTranslations('friends'), short = useShort(), steps = t.raw('steps') as string[][]
  const pc = (side: 'a' | 'b', names: string[], label: string) => (
    <figure className={s.pc} data-side={side}>
      <div className={s.glass}>
        {[...new Set(names)].map((n) => (
          <Image key={n} src={`/screens/${n}-${short}.webp`} alt="" width={2560} height={1440} sizes="(max-width: 860px) 96vw, 62vw" quality={90}
            data-steps={names.map((x, i) => (x === n ? i + 1 : '')).join(' ')} />
        ))}
      </div>
      <figcaption>{label}</figcaption>
    </figure>
  )
  return (
    <Scrub screens={4.6} steps={[0, .26, .5, .76]} className={s.scene} label="friends" id="friends-scene">
      <div className={s.head}><h2 id="friends">{t('title')}</h2><p>{t('text')}</p></div>
      <div className={s.table} aria-hidden="true">
        {pc('a', LEFT, t('pcA'))}{pc('b', RIGHT, t('pcB'))}
        <svg className={s.wire} viewBox="0 0 100 10" preserveAspectRatio="none"><path d="M0 5H100" /><path d="M0 5H100" pathLength="1" /></svg>
        <div className={s.match}><Image src="/shots/hall-aim-large.webp" alt="" fill sizes="100vw" quality={75} /></div>
      </div>
      <ol className={s.steps}>
        {steps.map(([name, text, alt], i) => <li key={name} data-n={i + 1}><h3>{name}</h3><p>{text}</p><span className="visually-hidden">{alt}</span></li>)}
      </ol>
      <div className={s.foot}><p className="caption">{t('caption')}</p><Link className="link" href={{ pathname: '/download', hash: 'host' }}>{t('link')}</Link></div>
    </Scrub>
  )
}
