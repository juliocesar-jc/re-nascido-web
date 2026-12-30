'use client'

import Image from 'next/image'
import { useTranslations } from 'next-intl'
import { PanelButton } from '../parts'
import { Scrub } from '../Scrub'
import { useShort } from '../Screen'
import s from './PanelDemo.module.css'

/** A real match fills the window. The scroll presses F8, the panel of the program slides in over it, and turns to its second page. */
export function PanelDemo() {
  const t = useTranslations('f8'), short = useShort(), steps = t.raw('steps') as string[][], alt = t.raw('alt') as string[]
  return (
    <Scrub screens={4} steps={[.16, .4, .68]} className={s.scene} label="f8" id="f8-scene">
      <div className={s.game}>
        <Image src="/shots/hall-aim-large.webp" alt={alt[0]} fill sizes="100vw" quality={75} />
        <Image src="/shots/rocket-large.webp" alt="" fill sizes="100vw" quality={75} />
      </div>
      <div className={s.panels}>
        <Image src={`/screens/f8-friends-${short}.webp`} alt={alt[1]} width={880} height={1128} sizes="(max-width: 860px) 80vw, 440px" quality={90} />
        <Image src={`/screens/f8-bots-${short}.webp`} alt={alt[2]} width={880} height={1180} sizes="(max-width: 860px) 80vw, 440px" quality={90} />
      </div>
      <div className={s.text}>
        <h2 id="f8">{t('title')}</h2>
        <kbd className={s.key} aria-hidden="true">F8</kbd>
        <ol>{steps.map(([name, text], i) => <li key={name} data-n={i + 1}><h3>{name}</h3><p>{text}</p></li>)}</ol>
      </div>
      <div className={s.foot}><p>{t('note')}</p><p className="caption">{t('caption')}</p><PanelButton>{t('button')}</PanelButton></div>
    </Scrub>
  )
}
