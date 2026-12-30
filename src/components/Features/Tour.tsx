'use client'

import { createContext, useCallback, useContext, useEffect, useLayoutEffect, useRef, useState, type CSSProperties, type ReactNode } from 'react'
import { Capture } from '../parts'
import { useShort } from '../Screen'
import s from './Tour.module.css'

/**
 * A picture of public/screens, measured in pixels of the launcher (half of the file). `x`, `y` and `v` = left side, top and width of
 * what is seen of it. `from` and `to` = first and last line of the still one, which leaves out the empty part of the screen.
 */
export interface Shot { id: string; alt: string; x?: number; y?: number; v?: number; from?: number; to?: number; w?: number; h?: number }
/** x, y, width and height of the lit part, in pixels of the launcher. */
export type Area = [number, number, number, number]

/** The picture under its camera. Only the lit part keeps its light. The style sheet does the framing, so it follows the window. */
function Plane({ shot: { id, alt, x = 58, y = 0, v = 625, w = 1280, h = 720 }, area, on }: { shot: Shot; area?: Area; on: boolean }) {
  const [ax, ay, aw, ah] = area ?? [0, 0, w, h]
  return (
    <div className={s.plane} data-on={on || undefined} inert={!on} style={{ '--x': x, '--y': y, '--v': v, '--pw': w, '--ph': h, '--ax': ax, '--ay': ay, '--aw': aw, '--ah': ah } as CSSProperties}>
      <Capture src={`/screens/${id}.webp`} alt={alt} w={w * 2} h={h * 2} sizes="(max-width: 899px) 250vw, 1500px" />
      <i data-on={!!area || undefined} />
    </div>
  )
}

/** One screen, still, with its lit part. In a tour it only shows where the big picture does not fit. */
export function Still({ shot, area }: { shot: Shot; area?: Area }) {
  const { v = 625, from = 115, to = 611 } = shot
  return <div className={`${s.view} ${s.still}`} style={{ '--r': v / (to - from), '--top': from } as CSSProperties}><Plane shot={shot} area={area} on /></div>
}

const Look = createContext(() => {})

/**
 * Text on one side, the launcher on the other. The picture stays while the text goes by, and shows what the paragraph being read
 * is about: every element with data-screen (and data-area) says which screen, and where in it. The mouse or the focus on a part also calls it.
 */
export function Tour({ shots, children }: { shots: Shot[]; children: ReactNode }) {
  const root = useRef<HTMLDivElement>(null), big = useRef<HTMLDivElement>(null), held = useRef(false), [now, setNow] = useState({ screen: shots[0].id, area: '' })
  const look = useCallback((to?: HTMLElement) => {
    // the last scroll of a page that is closing may still ask, and a picture seen whole stays until it is closed
    if (!root.current || root.current.querySelector('dialog[open]')) return
    const steps = [...root.current.querySelectorAll<HTMLElement>('[data-screen]')]
    const e = to ?? steps.findLast((x) => x.getBoundingClientRect().top < innerHeight * .5) ?? steps[0]
    steps.forEach((x) => x.toggleAttribute('data-on', x === e))
    const { screen = '', area = '' } = e.dataset
    held.current = !!big.current?.contains(document.activeElement)
    setNow((n) => n.screen === screen && n.area === area ? n : { screen, area })
  }, [])
  useEffect(() => {
    const e = root.current!; let id = 0
    const f = () => { id ||= requestAnimationFrame(() => { id = 0; look() }) }
    const over = (x: Event) => { const to = (x.target as Element).closest<HTMLElement>('[data-screen]'); if (to) look(to) }, enter = (x: PointerEvent) => { if (x.pointerType === 'mouse') over(x) }
    look(); addEventListener('scroll', f, { passive: true }); addEventListener('resize', f); e.addEventListener('pointerover', enter); e.addEventListener('focusin', over)
    return () => { cancelAnimationFrame(id); removeEventListener('scroll', f); removeEventListener('resize', f); e.removeEventListener('pointerover', enter); e.removeEventListener('focusin', over) }
  }, [look])
  // the keyboard may be on the picture that goes away: it stays on the picture
  useLayoutEffect(() => { if (held.current) big.current?.querySelector<HTMLElement>('[data-on] > button')?.focus({ preventScroll: true }) }, [now.screen])
  const area = now.area ? now.area.split(' ').map(Number) as Area : undefined
  return (
    <div className={s.tour} ref={root}>
      <div><Look value={look}>{children}</Look></div>
      <div ref={big} className={`${s.view} ${s.big}`}>{shots.map((x) => <Plane key={x.id} shot={x} area={x.id === now.screen ? area : undefined} on={x.id === now.screen} />)}</div>
    </div>
  )
}

/** A part of a tour whose screen the visitor can see in the three languages: the picture changes at once, as the program does. */
export function Speak({ shots, area, label, names, className, children }: { shots: Record<string, Shot>; area: Area; label: string; names: Record<string, string>; className: string; children: ReactNode }) {
  const [lang, setLang] = useState(useShort()), look = useContext(Look)
  useEffect(() => look(), [lang, look])
  return (
    <div className={className} data-screen={shots[lang].id} data-area={area.join(' ')}>
      {children}
      <div className={s.speak}>
        <p>{label}</p>
        <div role="group" aria-label={label}>
          {Object.keys(shots).map((l) => <button key={l} type="button" className="row" lang={l} aria-pressed={l === lang} data-on={l === lang || undefined} onClick={() => setLang(l)}>{names[l]}</button>)}
        </div>
        <Still shot={shots[lang]} area={area} />
      </div>
    </div>
  )
}
