'use client'

import { createContext, useCallback, useContext, useEffect, useLayoutEffect, useMemo, useRef, useState, type CSSProperties, type ReactNode } from 'react'
import { usePreferences } from '@/preferences'
import type { Director, Track } from '@/scene/director'
import s from './Stages.module.css'

/*
 * 3D of the whole page. <Stages> holds one fixed canvas behind everything. A <StageTrack> is a transparent stretch of the
 * page through which the canvas is seen: while it scrolls by, its set plays from 0 to 1. Everything else in the page needs
 * an opaque background. Without 3D (weak device, reduced motion, short window) each track shows its still instead.
 */

export type Mode = 'waiting' | '3d' | 'light'
type StageName = 'station' | 'terminal' | 'gate'

/** Below this height the pinned part of a track does not fit, so the page uses the light version. */
const SHORT = '(max-height: 559px)'
let webgl2: boolean | null = null
/**
 * The same choice of the effect below, made while the page is still arriving: the light version is much shorter, and this way the
 * page has its real height before React wakes up. Nothing jumps, and a reload or an address with a #place finds its place.
 */
const EARLY = `(()=>{let q;try{q=JSON.parse(sessionStorage.getItem('re-nascido')||'{}').quality;${process.env.NODE_ENV === 'production' ? '' : "if(sessionStorage.getItem('layout-only'))return"}}catch{}const n=navigator,m=(x)=>matchMedia(x).matches,g=window.__webgl2=!!document.createElement('canvas').getContext('webgl2');if(q==='light'||q!=='full'&&(n.connection?.saveData||(n.deviceMemory??8)<4||m('(prefers-reduced-motion: reduce)'))||m('${SHORT}')||!g)document.querySelectorAll('[data-mode]').forEach((e)=>{e.dataset.mode='light'})})()`
/** True until the first home page of this visit has decided how it draws. */
let arriving = true

interface Context { mode: Mode; ready: Record<string, boolean>; add: (t: Track) => () => void; data: Record<string, number> }
const Ctx = createContext<Context | null>(null)
export const useStages = () => useContext(Ctx)!

export function Stages({ children }: { children: ReactNode }) {
  const canvas = useRef<HTMLCanvasElement>(null), tracks = useRef<Track[]>([]), paused = useRef(false)
  const [mode, setMode] = useState<Mode>('waiting'), [ready, setReady] = useState<Record<string, boolean>>({}), [short, setShort] = useState(false)
  const { motion, quality } = usePreferences(), [data] = useState<Record<string, number>>(() => ({ bots: 3, difficulty: 1, exploreOn: 0, exploreLift: 0, exploreShot: 0, exploreX: .5, exploreY: .5, exploreW: 1, exploreH: 1 }))

  useEffect(() => { paused.current = !motion }, [motion])
  useEffect(() => {
    const q = matchMedia(SHORT), f = () => setShort(q.matches)
    f(); q.addEventListener('change', f)
    return () => q.removeEventListener('change', f)
  }, [])

  // the light version is much shorter than the 3D one: what the visitor has in front stays in front when one becomes the other
  const kept = useRef<{ el: Element; top: number } | null>(null), settled = useRef(false)
  const hold = useCallback(() => {
    const near = (e: Element | null, a: number, b: number) => { const t = e?.getBoundingClientRect().top ?? NaN; return t >= a && t <= b }
    let el: Element | null = location.hash ? document.getElementById(decodeURIComponent(location.hash.slice(1))) : null
    // the address points to a place of the page and the visitor is there
    if (!near(el, -120, 160)) {
      el = null
      // on a reload or a step back the browser has already put the page at the height it had: nothing to correct
      const opened = arriving && (performance.getEntriesByType('navigation')[0] as PerformanceNavigationTiming | undefined)?.type === 'navigate'
      if ((settled.current || opened) && scrollY > innerHeight * .2) el = [...document.querySelectorAll('section, footer')].findLast((x) => { const b = x.getBoundingClientRect(); return b.top <= innerHeight * .4 && b.bottom > innerHeight * .4 }) ?? null
    }
    // what is inside a pinned scene does not move with the page: its section does
    el = el?.closest('section') ?? el
    const top = el?.getBoundingClientRect().top ?? 0
    kept.current = el && { el, top: el.matches('[data-stage]') ? Math.max(0, top) : top }
  }, [])
  useLayoutEffect(() => {
    const k = kept.current; kept.current = null
    if (!k?.el.isConnected) return
    const put = () => { const d = k.el.getBoundingClientRect().top - k.top; if (Math.abs(d) > 1) scrollBy({ top: d, behavior: 'instant' }) }
    put(); const id = requestAnimationFrame(put)
    return () => cancelAnimationFrame(id)
  }, [mode])

  // the 3D is only downloaded by who will see it
  useEffect(() => {
    const nav = navigator as Navigator & { connection?: { saveData?: boolean }; deviceMemory?: number }
    const weak = nav.connection?.saveData || (nav.deviceMemory ?? 8) < 4 || matchMedia('(prefers-reduced-motion: reduce)').matches
    webgl2 ??= (window as { __webgl2?: boolean }).__webgl2 ?? !!document.createElement('canvas').getContext('webgl2')
    const left = new AbortController()
    let director: Director | null = null, late = 0
    const decide = () => { settled.current = true; arriving = false }
    const light = () => { hold(); decide(); setMode('light') }
    const id = setTimeout(async () => {
      // for scripts/check.mjs: the layout of the 3D version without drawing it, so that clicks and swipes can be tested anywhere
      if (process.env.NODE_ENV !== 'production' && sessionStorage.getItem('layout-only')) { setReady({ station: true, terminal: true, gate: true }); decide(); return setMode('3d') }
      if (quality === 'light' || (quality === 'auto' && weak) || short || !webgl2) return light()
      try {
        const { createDirector } = await import('@/scene/director')
        if (left.signal.aborted || !canvas.current) return
        director = createDirector(canvas.current, {
          level: quality === 'full' ? 'high' : 'auto', tracks: tracks.current, data, paused: () => paused.current, signal: left.signal,
          stages: { station: async () => (await import('@/scene/station')).createStation, terminal: async () => (await import('@/scene/terminal')).createTerminal, gate: async () => (await import('@/scene/gate')).createGate },
          onReady: (n) => { clearTimeout(late); decide(); setReady((r) => ({ ...r, [n]: true })); setMode('3d') },
          onLost: () => { left.abort(); light() },
        })
        // a slow connection: after a while the pictures are better than the dark. Who asked for the full quality waits
        if (quality !== 'full') late = window.setTimeout(() => { left.abort(); light() }, 12000)
        if (process.env.NODE_ENV !== 'production') Object.assign(window, { __director: director, __data: data })
      } catch (e) {
        if (process.env.NODE_ENV !== 'production') console.warn(e)
        if (!left.signal.aborted) light()
      }
    }, 40)
    return () => { clearTimeout(id); clearTimeout(late); left.abort(); director = null; if (settled.current) hold(); setReady({}); setMode('waiting') }
  }, [quality, short, data, hold])

  const add = useCallback((t: Track) => { tracks.current.push(t); return () => { tracks.current.splice(tracks.current.indexOf(t), 1) } }, [])
  const value = useMemo(() => ({ mode, ready, add, data }), [mode, ready, add, data])
  return (
    <Ctx.Provider value={value}>
      <canvas ref={canvas} className={s.canvas} aria-hidden="true" data-mode={mode} suppressHydrationWarning />
      <div className={s.page} data-mode={mode} suppressHydrationWarning>{children}</div>
      {/* it only runs in the HTML that comes from the server; React must not see a program in it */}
      <script type={typeof window === 'undefined' ? undefined : 'application/json'} suppressHydrationWarning dangerouslySetInnerHTML={{ __html: EARLY }} />
    </Ctx.Provider>
  )
}

/**
 * A pinned stretch of the page over a set. `screens` = how many windows of scroll it lasts. `still` = picture of the light version
 * (public/scene/<still>.webp and <still>-tall.webp). `parts` = points of the progress where data-part changes, for the texts.
 * Children are drawn over the set, inside the pinned area. `onProgress` runs on every scroll frame, outside React.
 * `from`: takes over from the track right above in one take (see JOIN in director.ts). `into`: the track right below does that to
 * this one. data-phase is 'in' and 'out' during those changes, when the texts step back and leave the scene to the camera.
 */
export function StageTrack({ stage, act = '', screens, still, parts = [], from, into, id, className, onProgress, children }: {
  stage: StageName; act?: string; screens: number; still: string; parts?: number[]; from?: 'focus' | 'dark'; into?: boolean; id?: string; className?: string; onProgress?: (p: number, el: HTMLElement) => void; children?: ReactNode
}) {
  const el = useRef<HTMLElement>(null), { mode, ready, add } = useStages(), cb = useRef(onProgress), cut = parts.join()
  useEffect(() => { cb.current = onProgress })
  useEffect(() => add({ el: el.current!, stage, act, from }), [add, stage, act, from])
  useEffect(() => {
    const e = el.current!, points = cut ? cut.split(',').map(Number) : []
    let id = 0
    const read = () => {
      id = 0
      const b = e.getBoundingClientRect(), p = Math.min(1, Math.max(0, -b.top / Math.max(1, b.height - innerHeight)))
      e.dataset.part = String(points.filter((x) => p >= x).length); cb.current?.(p, e)
      e.dataset.phase = from && -b.top < innerHeight * .3 ? 'in' : into && b.bottom < innerHeight * 1.4 ? 'out' : 'on'
    }
    const f = () => { id ||= requestAnimationFrame(read) }
    read(); addEventListener('scroll', f, { passive: true }); addEventListener('resize', f)
    return () => { cancelAnimationFrame(id); removeEventListener('scroll', f); removeEventListener('resize', f) }
  }, [cut, mode, from, into])
  return (
    <section ref={el} id={id} className={`${s.track} ${className ?? ''}`} data-stage={stage} data-mode={mode === 'light' ? 'light' : ready[stage] ? '3d' : 'waiting'} data-part="0" data-from={from} suppressHydrationWarning
      style={{ '--screens': screens, '--still': `url(/scene/${still}.webp)`, '--still-tall': `url(/scene/${still}-tall.webp)` } as CSSProperties}>
      <div className={s.pinned}><div className={s.still} aria-hidden="true" />{children}</div>
    </section>
  )
}
