'use client'

import { useEffect, useState, type ReactNode } from 'react'
import { useTranslations } from 'next-intl'
import { Link } from '@/i18n/navigation'
import { isReturn } from '@/motion'
import { StageTrack, useStages } from './Stages'
import s from './Walk.module.css'

/** The hall: title screen, the walk with the bots, and the computer of the front desk. */
export function Walk({ children, into }: { children: ReactNode; into?: boolean }) {
  const t = useTranslations('walk'), { data } = useStages()
  const [bots, setBots] = useState(3), [level, setLevel] = useState(1)
  useEffect(() => { Object.assign(data, { bots, difficulty: level }) }, [data, bots, level])

  /** The texts out of their turn stay reachable by keyboard and screen reader: focus walks to them. */
  const walkTo = (part: string, p: number) => (e: React.FocusEvent) => {
    const el = e.currentTarget.closest('section[data-stage]') as HTMLElement
    if (isReturn(e.target) || el.dataset.mode === 'light' || el.dataset.part === part) return
    scrollTo({ top: el.offsetTop + p * (el.offsetHeight - innerHeight) })
  }
  const levels = t.raw('levels') as string[]
  return (
    <StageTrack stage="station" act="walk" screens={5.8} still="still-hall" parts={[.06, .36, .7, .97]} into={into} className={s.walk}>
      <div className={s.title} onFocus={walkTo('0', 0)}>{children}</div>
      <p className={`${s.speech} ${s.t1}`}>{t('off')}</p>
      <div className={`${s.bots} ${s.t2}`} role="region" onFocus={walkTo('2', .55)} aria-labelledby="bots-title">
        <h2 className="h2" id="bots-title">{t('botsTitle')}</h2>
        <p>{t('botsText')}</p>
        <div className={s.rows}>
          <Stepper name={t('bots')} values={['1', '2', '3', '4', '5']} value={bots - 1} onChange={(v) => setBots(v + 1)} less={t('less')} more={t('more')} />
          <Stepper name={t('difficulty')} values={levels} value={level} onChange={setLevel} less={t('less')} more={t('more')} />
        </div>
        <p className={s.note}>{t('note')}</p>
        <Link className="link" href="/features">{t('botsLink')}</Link>
      </div>
      <p className={`${s.speech} ${s.t3}`}>{t('on')}</p>
    </StageTrack>
  )
}

/** The three medals go into the plate under the statue, and the passage opens. */
export function Passage({ from, into }: { from?: 'focus'; into?: boolean }) {
  const t = useTranslations('passage'), m = t.raw('medals') as string[][]
  return (
    <StageTrack stage="station" act="medals" screens={5} still="still-statue" parts={[.04, .34, .47, .6, .73, .97]} from={from} into={into} className={s.passage}>
      <div className={s.medals}>
        <h2 className="h2">{t('title')}</h2>
        <ol>{m.map(([name, text]) => <li key={name}><b>{name}</b> {text}</li>)}</ol>
        <p className={s.open}>{t('open')}</p>
      </div>
    </StageTrack>
  )
}

/** Option row of the launcher: label, arrows and one mark per value. */
function Stepper({ name, values, value, onChange: m, less, more }: { name: string; values: string[]; value: number; onChange: (v: number) => void; less: string; more: string }) {
  const n = values.length
  return (
    <div className={`row ${s.row}`} role="group" aria-label={name}>
      <span>{name}</span>
      <span className={s.value}>
        <button type="button" aria-label={`${name}: ${less}`} aria-disabled={value === 0} onClick={() => { if (value > 0) m(value - 1) }}><Arrow r /></button>
        <span className={s.middle}>
          <span aria-live="polite">{values[value]}</span>
          <span className={s.marks} aria-hidden="true">{values.map((v, i) => <i key={v} data-on={i === value || undefined} />)}</span>
        </span>
        <button type="button" aria-label={`${name}: ${more}`} aria-disabled={value === n - 1} onClick={() => { if (value < n - 1) m(value + 1) }}><Arrow /></button>
      </span>
    </div>
  )
}

const Arrow = ({ r }: { r?: boolean }) => (
  <svg viewBox="-3 -5.5 6 11" width="8" height="14" aria-hidden="true" style={r ? { rotate: '180deg' } : undefined}><path d="M-2.3-4.35 2.3 0-2.3 4.35" fill="none" stroke="currentColor" strokeWidth="1.35" /></svg>
)
