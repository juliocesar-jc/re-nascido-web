'use client'

import Image from 'next/image'
import { useCallback, useEffect, useRef, useState, type CSSProperties, type KeyboardEvent } from 'react'
import { useLocale, useTranslations } from 'next-intl'
import gsap from 'gsap'
import { usePreferences } from '@/preferences'
import { SHOTS, SPOTS, type Spot } from '@/scene/terminal-spots'
import { useDrag } from '@/drag'
import { isReturn, useMotion } from '@/motion'
import { StageTrack, useStages } from './Stages'
import s from './Explore.module.css'

/** Point of the scroll where the camera stops in front of the monitor and the list appears. */
const READY = .6
const NARROW = '(max-width: 760px), (max-aspect-ratio: 85/100)'

/** Part of the capture in a 16:10 picture, for the light version. */
function crop({ area: [x, y, w, h] }: Spot) {
  const cw = Math.min(1280, Math.max(w + 40, (h + 30) * 1.6)), ch = cw / 1.6, cx = Math.min(1280 - cw, Math.max(0, x + w / 2 - cw / 2)), cy = Math.min(720 - ch, Math.max(0, y + h / 2 - ch / 2))
  return { width: `${(1280 / cw) * 100}%`, left: `${(-cx / cw) * 100}%`, top: `${(-cy / ch) * 100}%` } as CSSProperties
}

/**
 * The launcher on the computer of the front desk. The scroll turns the camera around it; then each row opens a sentence
 * and takes the camera to that part of the screen (src/scene/terminal.ts reads the numbers written here).
 */
export function Explore({ from, into }: { from?: 'focus'; into?: boolean }) {
  const t = useTranslations('explore'), locale = useLocale(), { mode, data } = useStages(), { motion } = usePreferences(), calm = !useMotion()
  const [open, setOpen] = useState(-1), [ready, setReady] = useState(false), [narrow, setNarrow] = useState(false), [alone, setAlone] = useState(true)
  const list = useRef<HTMLUListElement>(null), track = useRef<HTMLElement | null>(null), bySwipe = useRef(false), aim = useRef(-1), light = mode === 'light'
  useDrag(list, narrow && !light)
  const items = SPOTS.map((x) => { const [name, text, alt] = t.raw(`items.${x.id}`) as string[]; return { ...x, name, text, alt } })

  useEffect(() => {
    const q = matchMedia(NARROW), f = () => setNarrow(q.matches)
    f(); q.addEventListener('change', f)
    return () => q.removeEventListener('change', f)
  }, [])

  // on a phone the captions are cards that slide, so one of them is always open
  const shown = !ready ? -1 : narrow ? Math.max(0, open) : open
  useEffect(() => {
    if (light) return
    const seconds = motion ? 1.15 : .01, spot = SPOTS[shown]
    if (!spot) {
      gsap.set(data, { exploreShot: 0 })
      const g = gsap.to(data, { exploreOn: 0, exploreLift: 0, duration: seconds, ease: 'power3.inOut', overwrite: true })
      return () => { g.kill() }
    }
    const [x, y, w, h] = spot.area, to = { exploreX: (x + w / 2) / 1280, exploreY: (y + h / 2) / 720, exploreW: w / 1280, exploreH: h / 720 }
    gsap.set(data, { exploreShot: spot.shot })
    const g = gsap.timeline()
    // from the whole computer it goes straight in; from another detail it steps back a little on the way
    if ((data.exploreOn ?? 0) < .05) gsap.set(data, { ...to, exploreOn: data.exploreOn ?? 0, exploreLift: 0 }); else g.to(data, { ...to, duration: seconds, ease: 'power3.inOut' }, 0).to(data, { exploreLift: 1, duration: seconds * .45, ease: 'sine.inOut' }, 0).to(data, { exploreLift: 0, duration: seconds * .6, ease: 'sine.inOut' }, seconds * .5)
    g.to(data, { exploreOn: 1, duration: seconds, ease: 'power3.inOut' }, 0)
    return () => { g.kill() }
  }, [shown, light, motion, data])

  const near = useRef(false)
  const onProgress = useCallback((p: number, el: HTMLElement) => {
    track.current = el
    setReady(p >= READY)
    // whoever arrives finds the first part already on the screen
    if (p >= READY && !near.current) setOpen((o) => Math.max(0, o))
    near.current = p >= READY
    if (p < READY - .04) setOpen(-1)
  }, [])

  /** The list only works in front of the monitor: a visitor who arrives by keyboard is taken there. */
  const arrive = () => {
    const el = track.current
    if (!el || light || ready) return
    scrollTo({ top: scrollY + el.getBoundingClientRect().top + (el.offsetHeight - innerHeight) * (READY + .12), behavior: 'instant' })
  }
  const slide = useCallback((i: number) => { const l = list.current, c = l?.children[i] as HTMLElement | undefined; if (l && c && narrow) { aim.current = i; l.scrollTo({ left: c.offsetLeft - (l.clientWidth - c.offsetWidth) / 2, behavior: motion ? 'smooth' : 'instant' }) } }, [narrow, motion])
  const touch = () => setAlone(false)
  // until somebody touches it, it shows one part after another, once, so that nobody takes the list for a drawing
  useEffect(() => {
    if (!alone || !ready || light || !motion || calm || shown < 0) return
    const id = setTimeout(() => { if (shown < SPOTS.length - 1) { setOpen(shown + 1); slide(shown + 1) } else setAlone(false) }, 6500)
    return () => clearTimeout(id)
  }, [alone, ready, light, motion, calm, shown, slide])
  const choose = (i: number) => { setOpen(i); if (i >= 0) slide(i) }
  const move = (d: number) => { const n = (shown + d + items.length) % items.length; choose(shown < 0 ? (d > 0 ? 0 : items.length - 1) : n); return n }

  const onKey = (e: KeyboardEvent) => {
    if (light || e.altKey || e.ctrlKey || e.metaKey) return
    const d = { ArrowDown: 1, ArrowRight: 1, ArrowUp: -1, ArrowLeft: -1 }[e.key], rows = list.current!.querySelectorAll<HTMLElement>('h3 button'), at = [...rows].indexOf(document.activeElement as HTMLElement)
    if (d) {
      e.preventDefault()
      const base = shown >= 0 ? shown : at >= 0 ? at : d > 0 ? -1 : 0, n = (base + d + items.length) % items.length
      choose(n); if (at >= 0) rows[n].focus({ preventScroll: true })
    } else if (e.key === 'Home' || e.key === 'End') { e.preventDefault(); const n = e.key === 'Home' ? 0 : items.length - 1; choose(n); if (at >= 0) rows[n].focus({ preventScroll: true }) }
    else if (e.key === 'Escape' && shown >= 0 && !narrow) { e.preventDefault(); close() }
  }
  const close = () => { const row = list.current?.querySelectorAll<HTMLElement>('h3 button')[shown]; setOpen(-1); row?.focus({ preventScroll: true }) }

  // swipe: the card in the middle is the one that is open. The cards that pass by on the way to a chosen one do not count
  const onSlide = () => {
    const l = list.current
    if (!l || !narrow || light || !ready || bySwipe.current) return
    bySwipe.current = true
    setTimeout(() => {
      bySwipe.current = false
      const c = l.scrollLeft + l.clientWidth / 2, i = [...l.children].findIndex((x) => { const e = x as HTMLElement; return c >= e.offsetLeft - 8 && c < e.offsetLeft + e.offsetWidth + 8 })
      if (aim.current >= 0 && i !== aim.current) return
      aim.current = -1; if (i >= 0) setOpen(i)
    }, 130)
  }

  return (
    <StageTrack stage="terminal" id="explore" screens={4.2} from={from} into={into} still="still-terminal" parts={[.26, READY]} className={s.track} onProgress={onProgress}>
      <div className={s.intro}>
        <h2 className="h2" id="explore-title">{t('title')}</h2>
        <p>{t('lead')}</p>
      </div>
      <div className={s.viewer} role="group" aria-label={t('label')} data-open={shown >= 0 || undefined} onKeyDown={onKey} onFocus={(e) => { if (!isReturn(e.target)) arrive() }} onPointerDownCapture={touch} onWheelCapture={(e) => { if (e.deltaX) touch() }} onKeyDownCapture={touch}>
        {/* above the list: a row that opens pushes down what is under it, and these buttons must stay under the pointer */}
        {!light && (
          <div className={s.nav}>
            <button type="button" onClick={() => move(-1)} aria-label={t('previous')}><svg viewBox="0 0 16 16" width="16" aria-hidden="true"><path d="M3 10.5 8 5.5l5 5" fill="none" stroke="currentColor" strokeWidth="1.5" /></svg></button>
            <button type="button" onClick={() => move(1)} aria-label={t('next')}><svg viewBox="0 0 16 16" width="16" aria-hidden="true"><path d="m3 5.5 5 5 5-5" fill="none" stroke="currentColor" strokeWidth="1.5" /></svg></button>
            <span className={s.count} aria-live={alone ? 'off' : 'polite'}>{shown >= 0 ? <><span className="visually-hidden">{items[shown].name}, </span>{t('of', { n: shown + 1, total: items.length })}</> : null}</span>
            {alone ? <span className={s.invite}>{t('invite')}</span> : <span className={s.hint} aria-hidden="true"><kbd>↑</kbd><kbd>↓</kbd>{t('choose')}</span>}
            <button type="button" className={s.close} onClick={close} disabled={shown < 0} aria-label={t('close')}><kbd>Esc</kbd>{t('leave')}</button>
          </div>
        )}
        <ul ref={list} className={s.list} onScroll={onSlide} onPointerDown={() => { aim.current = -1 }} onWheel={() => { aim.current = -1 }}>
          {items.map((x, i) => (
            <li key={x.id} data-on={i === shown || undefined} data-next={(!light && alone && i === shown + 1 && shown >= 0) || undefined}>
              <h3>
                {light ? x.name : (
                  <button type="button" className="row" id={`explore-${x.id}`} data-on={i === shown || undefined} aria-expanded={i === shown} aria-controls={`explore-text-${x.id}`} onClick={() => choose(i === shown && !narrow ? -1 : i)}>
                    {x.name}<span className={s.sign} aria-hidden="true" />
                  </button>
                )}
              </h3>
              <div className={s.body} id={`explore-text-${x.id}`} role={light ? undefined : 'region'} aria-labelledby={light ? undefined : `explore-${x.id}`}>
                <div>
                  <p>{x.text}</p>
                  <figure><Image src={`/screens/${SHOTS[x.shot]}-${locale.slice(0, 2)}.webp`} alt={x.alt} width={2560} height={1440} sizes="(max-width: 760px) 190vw, 1100px" quality={90} loading="lazy" style={crop(x)} /></figure>
                </div>
              </div>
            </li>
          ))}
        </ul>
      </div>
      <p className={`caption ${s.credit}`}>{t('caption')}</p>
    </StageTrack>
  )
}
