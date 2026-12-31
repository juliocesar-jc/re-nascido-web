'use client'

import { useRef, type CSSProperties, type FocusEvent } from 'react'
import { useFormatter, useTranslations } from 'next-intl'
import { Link } from '@/i18n/navigation'
import { isReturn } from '@/motion'
import { REPO } from '@/project'
import { Download } from './parts'
import { useRelease } from './Release'
import { StageTrack, useStages } from './Stages'
import s from './Finale.module.css'

/** Point of the scroll where the doors are open enough for the text to come in. */
const OPEN = .7
const i = (n: number) => ({ '--i': n }) as CSSProperties

/** End of the page: the blue gate opens, and beside it is everything needed to download. */
export function Finale({ from }: { from?: 'dark' }) {
  const t = useTranslations(), f = useFormatter(), version = useRelease(), box = useRef<HTMLDivElement>(null), { mode } = useStages()
  // someone who gets here with the keyboard is taken to where the doors are open
  const onFocus = (e: FocusEvent) => {
    const b = box.current!
    if (isReturn(e.target)) return
    if (mode === '3d' && b.querySelector('section')!.dataset.part === '0') b.scrollIntoView({ block: 'end', behavior: 'instant' })
  }
  return (
    <div ref={box} className={s.finale} data-mode={mode} suppressHydrationWarning>
      <div id="download" className={s.anchor} />
      <StageTrack stage="gate" screens={3.8} from={from} still="still-gate" parts={[OPEN]} className={s.track}>
        <div className={s.shade} aria-hidden="true" />
        <div className={s.text} role="region" aria-labelledby="download-title" onFocus={onFocus}>
          <h2 id="download-title" style={i(0)}>{t('download.title')}</h2>
          <p className={s.lead} style={i(1)}>{t('download.text')}</p>
          <div className={s.button} style={i(2)}><Download final /></div>
          <p className={s.file} style={i(3)}>
            <span>RE-NASCIDO.exe</span><span>{t('download.version', { number: version.number })}</span>
            <span>{f.number(version.megabytes)} MB</span>
          </p>
          <div className={s.needs} style={i(4)}>
            <p>{t('download.needs')}</p>
            <ul>{(t.raw('download.items') as string[]).map((x) => <li key={x}><svg viewBox="0 0 14 14" aria-hidden="true"><path d="M1.5 7.4 5.2 11 12.5 3" fill="none" stroke="currentColor" strokeWidth="1.5" /></svg>{x}</li>)}</ul>
          </div>
          <p className={s.links} style={i(5)}><Link className="link" href="/download">{t('download.guide')}</Link><a className="link" href={REPO}>{t('download.code')}</a></p>
        </div>
      </StageTrack>
    </div>
  )
}
