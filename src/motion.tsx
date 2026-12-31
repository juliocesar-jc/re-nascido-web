'use client'

import { useGSAP } from '@gsap/react'
import { gsap } from 'gsap'
import { ScrollTrigger } from 'gsap/ScrollTrigger'
import { SplitText } from 'gsap/SplitText'
import Lenis from 'lenis'
import { useLocale } from 'next-intl'
import { useEffect, useRef, useSyncExternalStore, type ReactNode } from 'react'
import { usePathname } from '@/i18n/navigation'
import type { Route } from '@/i18n/routing'
import { fold } from '@/fold'
import { usePreferences } from '@/preferences'

/*
 * Movement of the site. <Motion> goes once around the page (in the layout). It gives the wheel of a mouse a smooth glide and
 * keeps the scroll-linked parts measured. The page still scrolls by itself: sticky, anchors, keyboard, find in page and the back
 * button are the ones of the browser. Everything here stops with reduced motion and with the pause of the site panel.
 */

if (typeof window !== 'undefined') {
  gsap.registerPlugin(useGSAP, ScrollTrigger, SplitText)
  // the address bar of a phone coming and going is not a new window size
  ScrollTrigger.config({ ignoreMobileResize: true })
}
export { gsap, ScrollTrigger, SplitText, useGSAP }

const CALM = '(prefers-reduced-motion: reduce)', MOUSE = '(hover: hover) and (pointer: fine)'
function useMedia(query: string) {
  return useSyncExternalStore((f) => { const q = matchMedia(query); q.addEventListener('change', f); return () => q.removeEventListener('change', f) }, () => matchMedia(query).matches, () => false)
}
/** False with reduced motion in the system or movement paused in the panel. */
export function useMotion() {
  const calm = useMedia(CALM), { motion } = usePreferences()
  return motion && !calm
}
export const useMouse = () => useMedia(MOUSE)

/* ---------- pages opened in this tab, for the floor plan ---------- */
const KEY = 're-nascido-mapa', NONE: Route[] = []
let seen: Route[] | null = null
const readers = new Set<() => void>()
function visits() {
  if (seen) return seen
  try { const v = JSON.parse(sessionStorage.getItem(KEY) ?? '[]'); seen = Array.isArray(v) ? v : [] } catch { seen = [] }
  return seen!
}
function visit(route: Route) {
  if (visits().includes(route)) return
  seen = [...visits(), route]
  try { sessionStorage.setItem(KEY, JSON.stringify(seen)) } catch { /* private mode: only while the page is open */ }
  readers.forEach((f) => f())
}
export const useVisits = () => useSyncExternalStore((f) => { readers.add(f); return () => { readers.delete(f) } }, visits, () => NONE)

/* ---------- keyboard focus that comes back ---------- */
let before: EventTarget | null = null, last: EventTarget | null = null
if (typeof window !== 'undefined') addEventListener('focusin', (e) => { before = last; last = e.target }, true)
/**
 * True while the focus only returns to where it already was: a dialog that closes, or a window that comes back to the front.
 * The visitor did not walk there, so the page must not either.
 */
export const isReturn = (target: EventTarget) => before === target || !!(before as Element | null)?.closest?.('dialog')

let stop = () => {}
/** Ends what is left of the glide of the wheel. */
export const halt = () => stop()

/* ---------- provider ---------- */
const SCROLL_KEYS = new Set(['ArrowUp', 'ArrowDown', 'PageUp', 'PageDown', 'Home', 'End', ' ', 'Tab', 'f', 'g', 'F3'])

export function Motion({ children }: { children: ReactNode }) {
  const motion = useMotion(), mouse = useMouse(), route = usePathname(), locale = useLocale()
  const { motion: moving } = usePreferences()
  useEffect(() => visit(route as Route), [route])
  // for the style sheets: every page obeys the pause of the panel, also after a reload
  useEffect(() => { document.documentElement.dataset.motion = moving ? 'on' : 'paused' }, [moving])

  useEffect(() => {
    if (!motion || !mouse) return
    // open dialogs scroll by themselves
    const lenis = new Lenis({ autoRaf: false, lerp: .105, stopInertiaOnNavigate: true, prevent: (n) => n.nodeName === 'DIALOG' })
    const raf = (t: number) => lenis.raf(t * 1000)
    // whoever moves the page in another way wins over what is left of the glide
    const halt = () => { if (lenis.isScrolling === 'smooth') lenis.scrollTo(lenis.actualScroll, { immediate: true, force: true }) }
    const onKey = (e: KeyboardEvent) => { if (SCROLL_KEYS.has(e.key)) halt() }
    const onClick = (e: MouseEvent) => { if ((e.target as Element).closest?.('a[href*="#"]')) halt() }
    stop = halt
    lenis.on('scroll', ScrollTrigger.update); gsap.ticker.add(raf)
    addEventListener('keydown', onKey, true); addEventListener('click', onClick, true); addEventListener('popstate', halt)
    return () => { stop = () => {}; gsap.ticker.remove(raf); lenis.destroy(); removeEventListener('keydown', onKey, true); removeEventListener('click', onClick, true); removeEventListener('popstate', halt) }
  }, [motion, mouse])

  useEffect(() => {
    const f = (e: MouseEvent) => {
      const s = (e.target as Element).closest?.('summary')
      if (!s || e.defaultPrevented || !(s.parentElement instanceof HTMLDetailsElement)) return
      e.preventDefault(); halt(); fold(s, motion)
    }
    addEventListener('click', f)
    return () => removeEventListener('click', f)
  }, [motion])

  // fonts, pictures, the 3D mode, an open answer or another language change the height: measure again, once it is quiet
  useEffect(() => {
    let id = 0, height = 0, left = false
    const measure = () => { clearTimeout(id); id = window.setTimeout(() => { if (!left) ScrollTrigger.refresh(true) }, 180) }
    const size = new ResizeObserver(([e]) => { const h = Math.round(e.contentRect.height); if (h !== height) { height = h; measure() } })
    size.observe(document.body); void document.fonts?.ready.then(measure)
    return () => { left = true; clearTimeout(id); size.disconnect() }
  }, [locale, route])
  return children
}

/**
 * Text or block that arrives when it enters the window. `lines` slides each line out of a slot, for titles; without it the block
 * rises and lights up. What is already on the screen when the page loads does not move.
 */
export function Reveal({ children, lines, className, delay = 0 }: { children: ReactNode; lines?: boolean; className?: string; delay?: number }) {
  const ref = useRef<HTMLDivElement>(null), motion = useMotion(), locale = useLocale()
  useGSAP(() => {
    const el = ref.current!
    if (!motion || el.getBoundingClientRect().top < innerHeight * .9) return
    const scrollTrigger = { trigger: el, start: 'top 88%', once: true }
    if (!lines) { gsap.from(el, { y: 34, opacity: 0, duration: 1.1, delay, ease: 'expo.out', clearProps: 'transform,opacity', scrollTrigger }); return }
    const target = el.querySelector('h1, h2, h3, p') ?? el
    const split = SplitText.create(target, {
      type: 'lines', mask: 'lines', linesClass: 'split-line', autoSplit: true,
      onSplit: (s) => {
        // room for the tails of g, j and p inside the slots
        s.lines.forEach((l) => { (l as HTMLElement).style.paddingBottom = '.22em' }); s.masks.forEach((m) => { (m as HTMLElement).style.marginBottom = '-.22em' })
        return gsap.from(s.lines, { yPercent: 115, duration: 1.15, delay, stagger: .09, ease: 'expo.out', scrollTrigger, onComplete: () => s.revert() })
      },
    })
    return () => split.revert()
  }, { dependencies: [motion, lines, delay, locale], revertOnUpdate: true })
  return <div ref={ref} className={className}>{children}</div>
}
