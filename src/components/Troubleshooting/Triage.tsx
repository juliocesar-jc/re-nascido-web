'use client'

import { Fragment, useEffect, useRef, useState, useSyncExternalStore, type CSSProperties, type KeyboardEvent, type MouseEvent as Press } from 'react'
import { useTranslations } from 'next-intl'
import { useDrag } from '@/drag'
import { useMotion } from '@/motion'
import { Ask } from './Ask'
import { Chart } from './Chart'
import { MOMENTS, SHEETS, type Moment } from './sheets'
import { isSheet, open, type, useFound, useOpen } from './state'
import s from './Troubleshooting.module.css'

/** From here on the sheet stands beside the list. Below it, each sheet opens under its own row. */
const WIDE = '(min-width: 1000px)'
const useWide = () => useSyncExternalStore((f) => { const q = matchMedia(WIDE); q.addEventListener('change', f); return () => q.removeEventListener('change', f) }, () => matchMedia(WIDE).matches, () => false)

/**
 * The visitor chooses a moment or says it in the field, gets the symptoms and opens the sheet of one. All the sheets are always in the
 * page: the address of each one works, and a browser without JavaScript shows them all.
 */
export function Triage() {
  const t = useTranslations('page-troubleshooting'), motion = useMotion(), wide = useWide(), { typed, found } = useFound(), id = useOpen()
  const [picked, setPicked] = useState<Moment | null>(null), [jump, setJump] = useState(0), jumped = useRef(-1)
  const box = useRef<HTMLDivElement>(null), strip = useRef<HTMLDivElement>(null)
  useDrag(strip)

  const asked = SHEETS.find((x) => x.id === id), moment = picked ?? asked?.moment ?? MOMENTS[0]
  const shown = found ? found.map((x) => SHEETS.find((y) => y.id === x)!) : SHEETS.filter((x) => x.moment === moment)
  // beside the list there is always a sheet; under the rows, only when asked for
  const current = asked && shown.includes(asked) ? asked : wide ? shown[0] : undefined

  // a link to a sheet, in any part of the page, and the back button of the browser
  useEffect(() => {
    const follow = () => { type(''); setPicked(null); setJump((n) => n + 1) }
    const onClick = (e: MouseEvent) => {
      const to = (e.target as Element).closest('a[href^="#"]')?.getAttribute('href')?.slice(1)
      if (!to || e.ctrlKey || e.metaKey || e.shiftKey || !isSheet(to)) return
      e.preventDefault(); open(to, true); follow()
    }
    const onBack = () => { if (!location.hash || isSheet(location.hash.slice(1))) follow() }
    document.addEventListener('click', onClick); addEventListener('popstate', onBack)
    return () => { document.removeEventListener('click', onClick); removeEventListener('popstate', onBack); type('') }
  }, [])
  // takes the visitor to the sheet that the address asks for, when the page opens too
  useEffect(() => {
    if (!asked || jumped.current === jump) return
    jumped.current = jump
    const chart = document.getElementById(asked.id)!
    ;(wide ? strip.current! : chart.previousElementSibling!).scrollIntoView({ block: 'start', behavior: 'instant' })
    chart.focus({ preventScroll: true })
  }, [asked, jump, wide])
  // on a phone the chosen moment may be out of the strip
  useEffect(() => {
    const l = strip.current!, b = l.querySelector<HTMLElement>('[aria-pressed="true"]')
    if (b && l.scrollWidth > l.clientWidth) l.scrollTo({ left: b.offsetLeft - (l.clientWidth - b.offsetWidth) / 2, behavior: motion ? 'smooth' : 'instant' })
  }, [moment, motion])

  const press = (e: Press<HTMLButtonElement>, to: string) => {
    const row = e.currentTarget, y = row.getBoundingClientRect().top
    jumped.current = jump
    open(current?.id === to && !wide ? '' : to)
    // the sheet that closes above it must not take the row away from the finger
    if (!wide) requestAnimationFrame(() => scrollBy({ top: row.getBoundingClientRect().top - y, behavior: 'instant' }))
  }
  const choose = (m: Moment) => { type(''); setPicked(m); open('') }
  const onKey = (e: KeyboardEvent) => {
    const rows = [...box.current!.querySelectorAll<HTMLElement>('h3:not([hidden]) > button')], at = rows.indexOf(e.target as HTMLElement)
    const to = { ArrowDown: at + 1, ArrowUp: at - 1, Home: 0, End: rows.length - 1 }[e.key]
    if (at < 0 || to === undefined) return
    e.preventDefault()
    if (to < 0) document.getElementById('ask')!.focus()
    else rows[Math.min(to, rows.length - 1)].focus()
  }

  return (
    <div className={s.triage}>
      <Ask />
      {/* the browser leaves a half hidden item where it is when the keyboard gets to it */}
      <div ref={strip} className={s.moments} role="group" aria-label={t('moments.label')} onFocus={(e) => { if (e.target.matches(':focus-visible')) e.target.scrollIntoView({ block: 'nearest', inline: 'center' }) }}>
        {MOMENTS.map((m) => <button key={m} type="button" aria-pressed={!found && m === moment} onClick={() => choose(m)}>{t(`moments.${m}`)}</button>)}
      </div>
      {found && !found.length && (
        <div className={s.nothing}>
          <p>{t.rich('nothing.text', { q: () => <q>{typed.trim().slice(0, 80)}</q> })}</p>
          <p><a className="link" href="#tests">{t('nothing.tests')}</a><a className="link" href="#report">{t('nothing.report')}</a></p>
        </div>
      )}
      <div ref={box} className={s.list} onKeyDown={onKey} style={{ '--n': SHEETS.length } as CSSProperties}>
        {[...shown, ...SHEETS.filter((x) => !shown.includes(x))].map((x) => {
          const here = shown.includes(x), on = x === current
          return (
            <Fragment key={x.id}>
              <h3 hidden={!here}>
                <button type="button" className="row" id={`${x.id}-name`} data-symptom={here || undefined} data-on={on || undefined} aria-expanded={on} aria-controls={x.id} onClick={(e) => press(e, x.id)}>
                  {t(`sheets.${x.id}.name`)}{found && <small>{t(`moments.${x.moment}`)}</small>}
                </button>
              </h3>
              <Chart sheet={x} hidden={!on} />
            </Fragment>
          )
        })}
      </div>
    </div>
  )
}
